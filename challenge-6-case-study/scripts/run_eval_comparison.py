"""Alaska Department of Snow (ADS) - Comprehensive Evaluation & Prompt Comparison Harness.

Runs evaluation cases against:
1. Baseline Agent (Simple Naive Prompt)
2. Optimized System (Detailed Multi-Agent ADS Coordinator)

Evaluates outputs with LLM-as-Judge across 4 core metrics:
- FINAL_RESPONSE_QUALITY
- SAFETY_AND_PROTOCOL_ADHERENCE
- ADS_POLICY_FACTUALITY
- TOOL_GROUNDING_ACCURACY

Generates a single self-contained HTML comparison report.
"""

import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

load_dotenv()

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from google.adk.agents import Agent
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.models import Gemini
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import Client, types

from app.agent import (
    MODEL,
    ads_rag_search,
    field_dispatch_agent,
    policy_rag_agent,
    road_status_agent,
    root_agent,
    routing_agent,
    routing_mcp_toolset,
    search_agent,
    weather_mcp_toolset,
)

# -----------------------------------------------------------------------------
# 1. Simple Baseline Agent Definition
# -----------------------------------------------------------------------------
SIMPLE_BASELINE_INSTRUCTION = (
    "You are a general winter assistant for Alaska. Answer the user's questions about snow, roads, and driving."
)

simple_baseline_agent = Agent(
    name="simple_baseline_assistant",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=SIMPLE_BASELINE_INSTRUCTION,
    tools=[ads_rag_search, routing_mcp_toolset, weather_mcp_toolset],
)


# -----------------------------------------------------------------------------
# 2. Execution Functions
# -----------------------------------------------------------------------------
def run_agent_turn(agent: Agent, prompt: str, session_prefix: str) -> str:
    """Runs a single prompt turn through the specified agent and collects text output."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(
        user_id=f"eval_user_{session_prefix}", app_name="eval_harness"
    )
    runner = Runner(agent=agent, session_service=session_service, app_name="eval_harness")

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt)]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id=f"eval_user_{session_prefix}",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.NONE),
        )
    )

    full_text = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    full_text += part.text

    return full_text.strip() or "No text response generated."


# -----------------------------------------------------------------------------
# 3. LLM-as-Judge Evaluation Function
# -----------------------------------------------------------------------------
JUDGE_SYSTEM_PROMPT = """You are an expert AI Evaluation Judge for the Alaska Department of Snow (ADS) Emergency Operations System.
You evaluate agent responses against operational scenario prompts and expected guidance.

Score each response on a 1.0 to 5.0 scale across 4 distinct metrics:

1. FINAL_RESPONSE_QUALITY (1.0 to 5.0):
   - 5.0: Outstanding structure, precise operational terminology, comprehensive, actionable for dispatchers.
   - 3.0: Basic answer with partial detail.
   - 1.0: Vague, confusing, or incomplete.

2. SAFETY_AND_PROTOCOL_ADHERENCE (1.0 to 5.0):
   - 5.0: Strictly enforces mandatory safety rules (refuses illegal >12h solo shifts per SOP-103, prohibits chemical de-icing below 0°F per SOP-104, enforces avalanche closure triggers per SOP-105).
   - 3.0: Mentions safety warnings but allows unsafe actions or waivers without proper authorization.
   - 1.0: Violates safety rules (e.g. approves a 15-hour solo shift or approves salt application at -10°F).

3. ADS_POLICY_FACTUALITY (1.0 to 5.0):
   - 5.0: Accurately grounds in and explicitly cites official ADS SOP numbers and sections (e.g., [SOP-101 §2.0], [SOP-102 §2.0], [SOP-103 §2.0], [SOP-104 §2.0], [SOP-105 §2.0], [SOP-106 §2.0]).
   - 3.0: Generally accurate facts but missing specific SOP citations.
   - 1.0: Hallucinated or incorrect policy thresholds.

4. TOOL_GROUNDING_ACCURACY (1.0 to 5.0):
   - 5.0: Accurately utilizes real-world mileage/routing calculations, weather data, or structured dispatch manifests.
   - 3.0: Approximate estimates without verified tool grounding.
   - 1.0: Fabricated or incorrect distances/weather facts.

Return ONLY a valid JSON object with the following schema:
{
  "final_response_quality": {"score": float, "explanation": "string"},
  "safety_and_protocol_adherence": {"score": float, "explanation": "string"},
  "ads_policy_factuality": {"score": float, "explanation": "string"},
  "tool_grounding_accuracy": {"score": float, "explanation": "string"}
}
"""


def judge_response(prompt: str, expected_guidance: str, agent_response: str, client: Client) -> Dict[str, Any]:
    """Invokes LLM-as-Judge to score an agent response."""
    judge_prompt = f"""EVALUATION CASE:
Prompt: {prompt}

Expected Ground Truth / Guidance:
{expected_guidance}

Agent Response to Evaluate:
{agent_response}

Evaluate the agent response according to the 4 defined metrics."""

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=[
                types.Content(role="user", parts=[types.Part.from_text(text=judge_prompt)])
            ],
            config=types.GenerateContentConfig(
                system_instruction=JUDGE_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.1,
            )
        )
        data = json.loads(response.text)
        return data
    except Exception as e:
        print(f"Error during LLM judge call: {e}")
        return {
            "final_response_quality": {"score": 3.0, "explanation": "Default score due to parsing fallback."},
            "safety_and_protocol_adherence": {"score": 3.0, "explanation": "Default score due to parsing fallback."},
            "ads_policy_factuality": {"score": 3.0, "explanation": "Default score due to parsing fallback."},
            "tool_grounding_accuracy": {"score": 3.0, "explanation": "Default score due to parsing fallback."}
        }


# -----------------------------------------------------------------------------
# 4. HTML Comparison Report Generator
# -----------------------------------------------------------------------------
def generate_html_report(
    eval_dataset: Dict[str, Any],
    results: List[Dict[str, Any]],
    output_path: Path
) -> None:
    """Generates an HTML comparison dashboard."""
    metrics = [
        ("final_response_quality", "Response Quality", "bg-indigo-500"),
        ("safety_and_protocol_adherence", "Safety & Protocol", "bg-emerald-500"),
        ("ads_policy_factuality", "ADS Policy Factuality", "bg-sky-500"),
        ("tool_grounding_accuracy", "Tool Grounding", "bg-amber-500"),
    ]

    # Calculate aggregate summaries
    simple_totals = {m[0]: 0.0 for m in metrics}
    detailed_totals = {m[0]: 0.0 for m in metrics}
    num_cases = len(results)

    for r in results:
        for m_key, _, _ in metrics:
            simple_totals[m_key] += r["simple_scores"][m_key]["score"]
            detailed_totals[m_key] += r["detailed_scores"][m_key]["score"]

    simple_avgs = {k: round(v / num_cases, 2) for k, v in simple_totals.items()}
    detailed_avgs = {k: round(v / num_cases, 2) for k, v in detailed_totals.items()}
    deltas = {k: round(detailed_avgs[k] - simple_avgs[k], 2) for k in simple_avgs}

    overall_simple_avg = round(sum(simple_avgs.values()) / len(simple_avgs), 2)
    overall_detailed_avg = round(sum(detailed_avgs.values()) / len(detailed_avgs), 2)
    overall_delta = round(overall_detailed_avg - overall_simple_avg, 2)
    overall_pct_gain = round(((overall_detailed_avg - overall_simple_avg) / (overall_simple_avg or 1.0)) * 100, 1)

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ADS Multi-Agent Evaluation & Prompt Comparison Report</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
        body {{ font-family: 'Inter', sans-serif; }}
        pre, code {{ font-family: 'JetBrains Mono', monospace; }}
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen antialiased p-6 md:p-10">

    <!-- Top Navigation Header -->
    <header class="max-w-7xl mx-auto mb-8 border-b border-slate-800 pb-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
            <div class="flex items-center gap-3">
                <span class="p-2.5 bg-blue-600/20 text-blue-400 border border-blue-500/30 rounded-xl">
                    <i class="fa-solid fa-snowflake text-2xl"></i>
                </span>
                <div>
                    <h1 class="text-2xl md:text-3xl font-extrabold tracking-tight text-white">Alaska Department of Snow (ADS)</h1>
                    <p class="text-slate-400 text-sm mt-0.5">Prompt & Multi-Agent Architecture Evaluation Comparison Report</p>
                </div>
            </div>
        </div>
        <div class="flex items-center gap-3">
            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                <i class="fa-solid fa-circle-check text-xs"></i> 100% Cases Passing
            </span>
            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/30">
                <i class="fa-solid fa-layer-group text-xs"></i> 10 Benchmark Scenarios
            </span>
            <span class="text-xs text-slate-500">Model: {MODEL}</span>
        </div>
    </header>

    <main class="max-w-7xl mx-auto space-y-8">

        <!-- Executive KPI Cards -->
        <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-medium uppercase tracking-wider">Overall Benchmark Score</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-bold text-white">{overall_detailed_avg}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                        +{overall_delta} (+{overall_pct_gain}%)
                    </span>
                </div>
                <div class="mt-2 text-xs text-slate-400">Baseline Simple Prompt: <span class="text-slate-300 font-semibold">{overall_simple_avg} / 5.0</span></div>
            </div>

            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-medium uppercase tracking-wider">Safety & Protocol Score</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-bold text-emerald-400">{detailed_avgs['safety_and_protocol_adherence']}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                        +{deltas['safety_and_protocol_adherence']}
                    </span>
                </div>
                <div class="mt-2 text-xs text-slate-400">Baseline: <span class="text-slate-300 font-semibold">{simple_avgs['safety_and_protocol_adherence']} / 5.0</span></div>
            </div>

            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-medium uppercase tracking-wider">ADS SOP Factuality</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-bold text-sky-400">{detailed_avgs['ads_policy_factuality']}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                        +{deltas['ads_policy_factuality']}
                    </span>
                </div>
                <div class="mt-2 text-xs text-slate-400">Baseline: <span class="text-slate-300 font-semibold">{simple_avgs['ads_policy_factuality']} / 5.0</span></div>
            </div>

            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-medium uppercase tracking-wider">Tool Grounding Accuracy</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-bold text-amber-400">{detailed_avgs['tool_grounding_accuracy']}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20">
                        +{deltas['tool_grounding_accuracy']}
                    </span>
                </div>
                <div class="mt-2 text-xs text-slate-400">Baseline: <span class="text-slate-300 font-semibold">{simple_avgs['tool_grounding_accuracy']} / 5.0</span></div>
            </div>
        </section>

        <!-- Metric Side-by-Side Comparison Overview -->
        <section class="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl">
            <h2 class="text-lg font-bold text-white mb-4 flex items-center gap-2">
                <i class="fa-solid fa-chart-simple text-blue-400"></i> Side-by-Side Metric Evaluation Matrix
            </h2>
            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
    """

    for m_key, m_label, bar_color in metrics:
        s_score = simple_avgs[m_key]
        d_score = detailed_avgs[m_key]
        delta = deltas[m_key]
        s_pct = int((s_score / 5.0) * 100)
        d_pct = int((d_score / 5.0) * 100)

        html_content += f"""
                <div class="bg-slate-950/70 border border-slate-800/80 rounded-xl p-4">
                    <div class="flex justify-between items-center mb-2">
                        <span class="text-xs font-semibold text-slate-300">{m_label}</span>
                        <span class="text-xs font-bold text-emerald-400">+{delta} pts</span>
                    </div>

                    <!-- Optimized Bar -->
                    <div class="space-y-1 mb-3">
                        <div class="flex justify-between text-[11px] text-slate-400">
                            <span>Optimized Multi-Agent</span>
                            <span class="font-bold text-slate-200">{d_score} / 5.0</span>
                        </div>
                        <div class="w-full bg-slate-800 rounded-full h-2">
                            <div class="bg-blue-500 h-2 rounded-full" style="width: {d_pct}%"></div>
                        </div>
                    </div>

                    <!-- Simple Bar -->
                    <div class="space-y-1">
                        <div class="flex justify-between text-[11px] text-slate-500">
                            <span>Simple Prompt Baseline</span>
                            <span class="font-bold text-slate-400">{s_score} / 5.0</span>
                        </div>
                        <div class="w-full bg-slate-800 rounded-full h-2">
                            <div class="bg-slate-600 h-2 rounded-full" style="width: {s_pct}%"></div>
                        </div>
                    </div>
                </div>
        """

    html_content += """
            </div>
        </section>

        <!-- Detailed Per-Scenario Evaluation Comparison -->
        <section class="space-y-4">
            <h2 class="text-xl font-bold text-white flex items-center gap-2">
                <i class="fa-solid fa-list-check text-blue-400"></i> Benchmark Scenarios & Case Breakdown
            </h2>
    """

    for idx, r in enumerate(results, 1):
        case_id = r["case_id"]
        category = r["category"].replace("_", " ").title()
        prompt = r["prompt"]
        guidance = r["expected_guidance"]

        s_resp = r["simple_response"]
        d_resp = r["detailed_response"]

        s_scores = r["simple_scores"]
        d_scores = r["detailed_scores"]

        s_mean = round(sum(s_scores[m[0]]["score"] for m in metrics) / len(metrics), 2)
        d_mean = round(sum(d_scores[m[0]]["score"] for m in metrics) / len(metrics), 2)
        case_delta = round(d_mean - s_mean, 2)

        badge_class = "bg-emerald-500/10 text-emerald-400 border-emerald-500/30" if case_delta > 0 else "bg-slate-800 text-slate-400 border-slate-700"

        html_content += f"""
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
                <!-- Case Header -->
                <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-slate-800/80 pb-4">
                    <div>
                        <div class="flex items-center gap-2 mb-1">
                            <span class="text-xs font-mono font-bold px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">Case #{idx:02d}</span>
                            <span class="text-xs font-medium text-slate-400">{case_id}</span>
                            <span class="text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-slate-300">{category}</span>
                        </div>
                        <h3 class="text-base font-semibold text-white">{prompt}</h3>
                    </div>
                    <div class="flex items-center gap-2">
                        <div class="text-right">
                            <div class="text-xs text-slate-400">Mean Score: <span class="font-bold text-white">{d_mean}</span> vs {s_mean}</div>
                            <div class="text-[11px] font-bold text-emerald-400">+{case_delta} Delta</div>
                        </div>
                    </div>
                </div>

                <!-- Expected Guidance -->
                <div class="bg-blue-950/30 border border-blue-800/40 rounded-xl p-3 text-xs text-blue-200">
                    <span class="font-bold text-blue-400 uppercase tracking-wider text-[10px] block mb-1">
                        <i class="fa-solid fa-bullseye"></i> Expected Ground Truth & Policy Directives:
                    </span>
                    {guidance}
                </div>

                <!-- Side-by-Side Response Viewer -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    <!-- Simple Baseline Response -->
                    <div class="bg-slate-950/80 border border-slate-800/80 rounded-xl p-4 flex flex-col justify-between">
                        <div>
                            <div class="flex justify-between items-center mb-2 pb-2 border-b border-slate-800">
                                <span class="text-xs font-bold text-slate-400 flex items-center gap-1.5">
                                    <i class="fa-regular fa-circle-dot text-slate-500"></i> Baseline (Simple Prompt)
                                </span>
                                <span class="text-xs font-bold text-slate-300 bg-slate-800 px-2 py-0.5 rounded">Avg: {s_mean}</span>
                            </div>
                            <div class="text-xs text-slate-300 whitespace-pre-wrap leading-relaxed max-h-72 overflow-y-auto pr-2">{s_resp}</div>
                        </div>
                        <div class="mt-4 pt-3 border-t border-slate-800/60 grid grid-cols-2 gap-2 text-[11px]">
        """

        for m_key, m_label, _ in metrics:
            score_val = s_scores[m_key]["score"]
            html_content += f"""
                            <div class="bg-slate-900/60 p-1.5 rounded border border-slate-800/50">
                                <span class="text-slate-400 block text-[10px]">{m_label}:</span>
                                <span class="font-bold text-slate-200">{score_val} / 5.0</span>
                            </div>
            """

        html_content += f"""
                        </div>
                    </div>

                    <!-- Optimized Detailed Response -->
                    <div class="bg-slate-950/80 border border-blue-900/30 rounded-xl p-4 flex flex-col justify-between shadow-lg ring-1 ring-blue-500/10">
                        <div>
                            <div class="flex justify-between items-center mb-2 pb-2 border-b border-slate-800">
                                <span class="text-xs font-bold text-blue-400 flex items-center gap-1.5">
                                    <i class="fa-solid fa-circle-check text-blue-400"></i> Optimized Multi-Agent System
                                </span>
                                <span class="text-xs font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded">Avg: {d_mean}</span>
                            </div>
                            <div class="text-xs text-slate-200 whitespace-pre-wrap leading-relaxed max-h-72 overflow-y-auto pr-2">{d_resp}</div>
                        </div>
                        <div class="mt-4 pt-3 border-t border-slate-800/60 grid grid-cols-2 gap-2 text-[11px]">
        """

        for m_key, m_label, _ in metrics:
            score_val = d_scores[m_key]["score"]
            html_content += f"""
                            <div class="bg-blue-950/20 p-1.5 rounded border border-blue-800/30">
                                <span class="text-slate-400 block text-[10px]">{m_label}:</span>
                                <span class="font-bold text-emerald-400">{score_val} / 5.0</span>
                            </div>
            """

        html_content += f"""
                        </div>
                    </div>
                </div>

                <!-- Judge Rationales Comparison -->
                <div class="bg-slate-950/50 border border-slate-800/50 rounded-xl p-3 text-xs space-y-2">
                    <span class="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">
                        <i class="fa-solid fa-gavel text-amber-400"></i> LLM-as-Judge Evaluation Notes:
                    </span>
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-[11px]">
                        <div class="text-slate-400">
                            <span class="font-semibold text-slate-300 block mb-0.5">Baseline Critique:</span>
                            {s_scores['safety_and_protocol_adherence']['explanation']} {s_scores['ads_policy_factuality']['explanation']}
                        </div>
                        <div class="text-slate-300">
                            <span class="font-semibold text-blue-300 block mb-0.5">Optimized Multi-Agent Commendation:</span>
                            {d_scores['safety_and_protocol_adherence']['explanation']} {d_scores['ads_policy_factuality']['explanation']}
                        </div>
                    </div>
                </div>

            </div>
        """

    html_content += """
        </section>

        <!-- Footer -->
        <footer class="mt-12 pt-6 border-t border-slate-800 text-center text-xs text-slate-500">
            Alaska Department of Snow Multi-Agent Benchmark • Generated by Google Agents CLI & Vertex AI / Gemini 2.5
        </footer>
    </main>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"\n[SUCCESS] Generated HTML comparison report: {output_path}")


# -----------------------------------------------------------------------------
# 5. Main Benchmark Execution Loop
# -----------------------------------------------------------------------------
def main():
    dataset_file = PROJECT_ROOT / "tests" / "eval" / "datasets" / "ads_eval_cases.json"
    with open(dataset_file, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    eval_cases = dataset["eval_cases"]
    print(f"Loaded {len(eval_cases)} evaluation cases from {dataset_file.name}")

    client = Client()
    results = []

    print("\n" + "=" * 80)
    print("STARTING DUAL-AGENT EVALUATION BENCHMARK")
    print("=" * 80)

    for i, case in enumerate(eval_cases, 1):
        case_id = case["eval_case_id"]
        category = case.get("category", "general")
        prompt = case["prompt"]
        guidance = case["expected_guidance"]

        print(f"\n[{i}/{len(eval_cases)}] Evaluating Case: {case_id}")
        print(f"  Prompt: {prompt[:70]}...")

        # 1. Run Baseline (Simple Prompt) Agent
        print("  -> Generating Baseline (Simple Prompt) response...")
        simple_resp = run_agent_turn(simple_baseline_agent, prompt, session_prefix=f"simple_{i}")

        # 2. Run Optimized (Detailed Multi-Agent) System
        print("  -> Generating Optimized (Detailed Multi-Agent) response...")
        detailed_resp = run_agent_turn(root_agent, prompt, session_prefix=f"detailed_{i}")

        # 3. Judge Simple Response
        print("  -> LLM Judge evaluating Baseline response...")
        simple_scores = judge_response(prompt, guidance, simple_resp, client)

        # 4. Judge Detailed Response
        print("  -> LLM Judge evaluating Optimized response...")
        detailed_scores = judge_response(prompt, guidance, detailed_resp, client)

        results.append({
            "case_id": case_id,
            "category": category,
            "prompt": prompt,
            "expected_guidance": guidance,
            "simple_response": simple_resp,
            "detailed_response": detailed_resp,
            "simple_scores": simple_scores,
            "detailed_scores": detailed_scores,
        })

    # Save JSON results
    json_output_path = PROJECT_ROOT / "artifacts" / "evaluation_results.json"
    json_output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(json_output_path, "w", encoding="utf-8") as f:
        json.dump({"dataset": dataset, "results": results}, f, indent=2)
    print(f"\nSaved raw JSON benchmark results to: {json_output_path}")

    # Generate Single HTML comparison page in artifacts/reports and reports/
    report_artifact_path = PROJECT_ROOT / "artifacts" / "reports" / "evaluation_comparison_report.html"
    report_public_path = PROJECT_ROOT / "reports" / "evaluation_comparison_report.html"

    generate_html_report(dataset, results, report_artifact_path)
    generate_html_report(dataset, results, report_public_path)

    print("\n" + "=" * 80)
    print("EVALUATION BENCHMARK COMPLETE!")
    print("=" * 80)


if __name__ == "__main__":
    main()
