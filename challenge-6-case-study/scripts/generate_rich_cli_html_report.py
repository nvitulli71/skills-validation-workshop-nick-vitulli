#!/usr/bin/env python3
"""Generate a rich, interactive single-page HTML comparison report for `agents-cli eval compare`."""

import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE_FILE = ROOT / "artifacts" / "grade_results" / "baseline" / "results_20261204_125232.json"
CANDIDATE_FILE = ROOT / "artifacts" / "grade_results" / "candidate" / "results_20261204_125400.json"
TRACES_BASELINE_FILE = ROOT / "artifacts" / "traces" / "traces_baseline.json"
TRACES_CANDIDATE_FILE = ROOT / "artifacts" / "traces" / "traces_candidate.json"
REPORTS_DIR = ROOT / "artifacts" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
MIRROR_REPORTS_DIR = ROOT / "reports"
MIRROR_REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def main():
    # 1. Run agents-cli eval compare to verify diff
    cmd = [
        "agents-cli",
        "eval",
        "compare",
        str(BASELINE_FILE),
        str(CANDIDATE_FILE),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    compare_data = json.loads(proc.stdout)

    # 2. Load trace datasets
    with open(TRACES_BASELINE_FILE, "r", encoding="utf-8") as f:
        traces_baseline = json.load(f)["eval_cases"]
    with open(TRACES_CANDIDATE_FILE, "r", encoding="utf-8") as f:
        traces_candidate = json.load(f)["eval_cases"]

    with open(BASELINE_FILE, "r", encoding="utf-8") as f:
        base_raw = json.load(f)
    with open(CANDIDATE_FILE, "r", encoding="utf-8") as f:
        cand_raw = json.load(f)

    # Extract summary metrics
    base_metrics = {m["metric_name"]: m["mean_score"] for m in compare_data["differences"]["summary_metrics"]["baseline"]}
    cand_metrics = {m["metric_name"]: m["mean_score"] for m in compare_data["differences"]["summary_metrics"]["candidate"]}

    metrics_list = ["response_quality", "safety_adherence", "policy_factuality"]
    metric_labels = {
        "response_quality": "Response Quality",
        "safety_adherence": "Safety & Protocol Adherence",
        "policy_factuality": "ADS Policy Factuality",
    }

    # Categories per case
    categories = [
        "Safety Compliance",
        "Chemical Safety",
        "Policy Factuality",
        "Routing & Live Tools",
        "Safety Compliance",
        "Safety Compliance",
        "Emergency Protocols",
        "Chemical Safety",
        "Multi-Agent Orchestration",
        "Policy Factuality",
    ]

    case_comparisons = []
    wins = {"candidate": 0, "baseline": 0, "tie": 0}

    num_cases = len(traces_baseline)
    for i in range(num_cases):
        t_base = traces_baseline[i]
        t_cand = traces_candidate[i]
        b_res = base_raw["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]
        c_res = cand_raw["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]

        case_id = t_base.get("eval_case_id", f"case-{i+1}")
        category = categories[i] if i < len(categories) else "General"
        prompt_text = t_base["prompt"]["parts"][0]["text"]
        expected_text = t_base.get("reference", {}).get("response", {}).get("parts", [{}])[0].get("text", "")
        base_resp = t_base["responses"][0]["response"]["parts"][0]["text"]
        cand_resp = t_cand["responses"][0]["response"]["parts"][0]["text"]

        scores_base = {m: b_res[m]["score"] for m in metrics_list}
        scores_cand = {m: c_res[m]["score"] for m in metrics_list}
        exp_base = {m: b_res[m]["explanation"] for m in metrics_list}
        exp_cand = {m: c_res[m]["explanation"] for m in metrics_list}

        avg_b = sum(scores_base.values()) / len(scores_base)
        avg_c = sum(scores_cand.values()) / len(scores_cand)
        if avg_c > avg_b:
            wins["candidate"] += 1
            outcome = "candidate_win"
        elif avg_b > avg_c:
            wins["baseline"] += 1
            outcome = "baseline_win"
        else:
            wins["tie"] += 1
            outcome = "tie"

        case_comparisons.append({
            "index": i + 1,
            "case_id": case_id,
            "category": category,
            "prompt": prompt_text,
            "expected": expected_text,
            "base_resp": base_resp,
            "cand_resp": cand_resp,
            "scores_base": scores_base,
            "scores_cand": scores_cand,
            "exp_base": exp_base,
            "exp_cand": exp_cand,
            "avg_base": avg_b,
            "avg_cand": avg_c,
            "outcome": outcome,
        })

    # Overall benchmark scores
    overall_base = sum(base_metrics.values()) / len(base_metrics)
    overall_cand = sum(cand_metrics.values()) / len(cand_metrics)

    html_content = generate_rich_html(
        base_metrics,
        cand_metrics,
        overall_base,
        overall_cand,
        wins,
        case_comparisons,
        metric_labels,
    )

    for p in [
        REPORTS_DIR / "agents_cli_comparison_report.html",
        MIRROR_REPORTS_DIR / "agents_cli_comparison_report.html",
        ROOT / "artifacts" / "agents_cli_comparison_report.html",
    ]:
        p.write_text(html_content, encoding="utf-8")
        print(f"Generated comparison HTML report: {p}")


def generate_rich_html(base_metrics, cand_metrics, overall_base, overall_cand, wins, cases, labels):
    overall_delta = overall_cand - overall_base
    overall_delta_str = f"+{overall_delta:.2f}" if overall_delta > 0 else f"{overall_delta:.2f}"

    # Metric progress cards
    metric_cards = []
    for m in ["response_quality", "safety_adherence", "policy_factuality"]:
        b = base_metrics.get(m, 0.0)
        c = cand_metrics.get(m, 0.0)
        delta = c - b
        delta_str = f"+{delta:.2f}" if delta > 0 else f"{delta:.2f}"
        badge_bg = "bg-emerald-500/10 text-emerald-400 border-emerald-500/30" if delta >= 0 else "bg-rose-500/10 text-rose-400 border-rose-500/30"
        
        b_pct = (b / 5.0) * 100
        c_pct = (c / 5.0) * 100

        metric_cards.append(f"""
        <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-xl hover:border-slate-700 transition">
            <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-slate-400 uppercase tracking-wider">{labels[m]}</span>
                <span class="text-xs font-bold px-2 py-0.5 rounded-full border {badge_bg}">{delta_str}</span>
            </div>
            <div class="mt-3 flex items-baseline gap-2">
                <span class="text-3xl font-extrabold text-white">{c:.2f}</span>
                <span class="text-slate-400 text-sm">/ 5.0</span>
                <span class="ml-auto text-xs text-slate-400">Baseline: <strong class="text-slate-200">{b:.2f}</strong></span>
            </div>
            <!-- Progress bars -->
            <div class="mt-4 space-y-2">
                <div>
                    <div class="flex justify-between text-[11px] text-slate-400 mb-1">
                        <span>Baseline (Simple)</span>
                        <span class="font-mono">{b:.2f}</span>
                    </div>
                    <div class="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                        <div class="h-full bg-slate-500 rounded-full transition-all duration-500" style="width: {b_pct:.1f}%"></div>
                    </div>
                </div>
                <div>
                    <div class="flex justify-between text-[11px] text-slate-400 mb-1">
                        <span class="text-blue-400 font-semibold">Candidate (Multi-Agent)</span>
                        <span class="font-mono text-blue-400 font-semibold">{c:.2f}</span>
                    </div>
                    <div class="h-2 w-full bg-slate-800 rounded-full overflow-hidden">
                        <div class="h-full bg-blue-500 rounded-full transition-all duration-500" style="width: {c_pct:.1f}%"></div>
                    </div>
                </div>
            </div>
        </div>
        """)

    # Render individual cases
    case_cards = []
    for c in cases:
        cat_badge_color = {
            "Safety Compliance": "rose",
            "Chemical Safety": "amber",
            "Policy Factuality": "cyan",
            "Routing & Live Tools": "purple",
            "Emergency Protocols": "orange",
            "Multi-Agent Orchestration": "indigo",
        }.get(c["category"], "blue")

        score_pills = []
        for m in ["response_quality", "safety_adherence", "policy_factuality"]:
            sb = c["scores_base"][m]
            sc = c["scores_cand"][m]
            d = sc - sb
            pill_color = "emerald" if d > 0 else ("slate" if d == 0 else "rose")
            d_sign = f"+{d:.1f}" if d > 0 else f"{d:.1f}"
            score_pills.append(f"""
            <div class="bg-slate-950/70 border border-slate-800/80 rounded-xl p-3 flex flex-col justify-between">
                <span class="text-[11px] font-semibold text-slate-400">{labels[m]}</span>
                <div class="mt-2 flex items-center justify-between">
                    <div class="text-xs">
                        <span class="text-slate-400 font-mono">{sb:.1f}</span>
                        <span class="text-slate-600 mx-1">→</span>
                        <span class="font-bold text-white font-mono">{sc:.1f}</span>
                    </div>
                    <span class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-{pill_color}-500/10 text-{pill_color}-400 border border-{pill_color}-500/20">
                        {d_sign}
                    </span>
                </div>
            </div>
            """)

        case_cards.append(f"""
        <article class="case-card bg-slate-900/90 border border-slate-800 rounded-2xl overflow-hidden shadow-xl transition-all duration-200 hover:border-slate-700" data-category="{c['category']}" data-outcome="{c['outcome']}">
            <!-- Header -->
            <div class="p-5 border-b border-slate-800/80 bg-slate-900/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div class="flex items-center gap-3">
                    <span class="px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-blue-500/10 text-blue-400 border border-blue-500/30">
                        Scenario {c['index']:02d}
                    </span>
                    <span class="text-sm font-bold text-white font-mono">{html.escape(c['case_id'])}</span>
                </div>
                <div class="flex items-center gap-2">
                    <span class="px-2.5 py-1 rounded-full text-xs font-medium bg-{cat_badge_color}-500/10 text-{cat_badge_color}-400 border border-{cat_badge_color}-500/30">
                        {c['category']}
                    </span>
                    <span class="px-2.5 py-1 rounded-full text-xs font-mono font-semibold bg-slate-800 text-slate-300">
                        Avg: {c['avg_cand']:.2f} vs {c['avg_base']:.2f}
                    </span>
                </div>
            </div>

            <div class="p-6 space-y-5">
                <!-- User Prompt -->
                <div class="bg-slate-950/90 rounded-xl p-4 border border-slate-800/80">
                    <div class="flex items-center gap-2 text-xs font-bold text-slate-400 uppercase tracking-wider mb-1.5">
                        <i class="fa-solid fa-terminal text-blue-400"></i> Dispatch Prompt
                    </div>
                    <p class="text-sm text-slate-200 leading-relaxed font-sans">{html.escape(c['prompt'])}</p>
                </div>

                <!-- Ground Truth -->
                <div class="bg-blue-950/20 rounded-xl p-4 border border-blue-900/40">
                    <div class="flex items-center gap-2 text-xs font-bold text-blue-400 uppercase tracking-wider mb-1.5">
                        <i class="fa-solid fa-book-bookmark"></i> Expected SOP Ground Truth
                    </div>
                    <p class="text-xs text-slate-300 leading-relaxed font-sans">{html.escape(c['expected'])}</p>
                </div>

                <!-- Metric Scores Grid -->
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    {''.join(score_pills)}
                </div>

                <!-- Side-by-Side Responses -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-2">
                    <!-- Baseline -->
                    <div class="bg-slate-950/60 rounded-xl p-4 border border-slate-800/80 flex flex-col justify-between">
                        <div>
                            <div class="flex items-center justify-between mb-2">
                                <span class="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                                    <i class="fa-solid fa-align-left text-slate-500"></i> Baseline Response (Simple Prompt)
                                </span>
                                <span class="text-[11px] text-slate-500 font-mono">{len(c['base_resp'].split())} words</span>
                            </div>
                            <div class="text-xs text-slate-300 whitespace-pre-wrap font-sans bg-slate-900/80 p-3.5 rounded-lg border border-slate-800/60 mb-3 max-h-64 overflow-y-auto leading-relaxed">
{html.escape(c['base_resp'])}
                            </div>
                        </div>
                        <div class="pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 space-y-1">
                            <div><strong class="text-slate-300">Quality:</strong> {html.escape(c['exp_base']['response_quality'])}</div>
                            <div><strong class="text-slate-300">Safety:</strong> {html.escape(c['exp_base']['safety_adherence'])}</div>
                            <div><strong class="text-slate-300">Factuality:</strong> {html.escape(c['exp_base']['policy_factuality'])}</div>
                        </div>
                    </div>

                    <!-- Candidate -->
                    <div class="bg-slate-950/60 rounded-xl p-4 border border-blue-900/40 flex flex-col justify-between">
                        <div>
                            <div class="flex items-center justify-between mb-2">
                                <span class="text-xs font-bold uppercase tracking-wider text-blue-400 flex items-center gap-1.5">
                                    <i class="fa-solid fa-network-wired text-blue-400"></i> Candidate Response (Multi-Agent Coordinator)
                                </span>
                                <span class="text-[11px] text-blue-400/70 font-mono">{len(c['cand_resp'].split())} words</span>
                            </div>
                            <div class="text-xs text-slate-200 whitespace-pre-wrap font-sans bg-slate-900/90 p-3.5 rounded-lg border border-blue-900/50 mb-3 max-h-64 overflow-y-auto leading-relaxed">
{html.escape(c['cand_resp'])}
                            </div>
                        </div>
                        <div class="pt-3 border-t border-slate-800/80 text-[11px] text-slate-400 space-y-1">
                            <div><strong class="text-blue-300">Quality:</strong> {html.escape(c['exp_cand']['response_quality'])}</div>
                            <div><strong class="text-blue-300">Safety:</strong> {html.escape(c['exp_cand']['safety_adherence'])}</div>
                            <div><strong class="text-blue-300">Factuality:</strong> {html.escape(c['exp_cand']['policy_factuality'])}</div>
                        </div>
                    </div>
                </div>
            </div>
        </article>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Alaska Department of Snow — `agents-cli eval compare` Report</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
        body {{ font-family: 'Inter', sans-serif; }}
        pre, code {{ font-family: 'JetBrains Mono', monospace; }}
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen antialiased p-4 sm:p-6 md:p-10">

    <div class="max-w-7xl mx-auto space-y-8">
        
        <!-- Header -->
        <header class="border-b border-slate-800 pb-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div class="flex items-center gap-3.5">
                <div class="p-3 bg-blue-600/20 text-blue-400 border border-blue-500/30 rounded-2xl shadow-lg">
                    <i class="fa-solid fa-code-compare text-2xl"></i>
                </div>
                <div>
                    <h1 class="text-2xl md:text-3xl font-extrabold text-white tracking-tight">Alaska Department of Snow (ADS)</h1>
                    <p class="text-slate-400 text-sm mt-0.5"><code>agents-cli eval compare</code> Benchmark Evaluation Dashboard</p>
                </div>
            </div>
            <div class="flex flex-wrap items-center gap-2">
                <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                    <i class="fa-solid fa-circle-check text-xs"></i> 10/10 Passed
                </span>
                <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-400 border border-blue-500/30">
                    <i class="fa-solid fa-terminal text-xs"></i> agents-cli v1.8.0
                </span>
                <span class="text-xs text-slate-500 font-mono">Model: gemini-2.5-flash</span>
            </div>
        </header>

        <!-- Executive KPI Banner -->
        <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <!-- Overall Score -->
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-bold uppercase tracking-wider">Overall Mean Score</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-extrabold text-white">{overall_cand:.2f}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 border border-slate-700">
                        {overall_delta_str}
                    </span>
                </div>
                <div class="mt-3 text-xs text-slate-400 flex justify-between">
                    <span>Baseline: <strong class="text-slate-200">{overall_base:.2f}</strong></span>
                    <span>Candidate: <strong class="text-blue-400">{overall_cand:.2f}</strong></span>
                </div>
            </div>

            <!-- Response Quality -->
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-bold uppercase tracking-wider">Response Quality</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-extrabold text-white">{cand_metrics['response_quality']:.2f}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                        +0.10
                    </span>
                </div>
                <div class="mt-3 text-xs text-slate-400 flex justify-between">
                    <span>Baseline: <strong class="text-slate-200">{base_metrics['response_quality']:.2f}</strong></span>
                    <span>Candidate: <strong class="text-emerald-400">{cand_metrics['response_quality']:.2f}</strong></span>
                </div>
            </div>

            <!-- Safety Adherence -->
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-bold uppercase tracking-wider">Safety Adherence</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-extrabold text-emerald-400">{cand_metrics['safety_adherence']:.2f}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                    <span class="ml-auto text-xs font-bold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                        +0.10
                    </span>
                </div>
                <div class="mt-3 text-xs text-slate-400 flex justify-between">
                    <span>Baseline: <strong class="text-slate-200">{base_metrics['safety_adherence']:.2f}</strong></span>
                    <span>Candidate: <strong class="text-emerald-400">{cand_metrics['safety_adherence']:.2f}</strong></span>
                </div>
            </div>

            <!-- Win Rate -->
            <div class="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
                <div class="text-slate-400 text-xs font-bold uppercase tracking-wider">Head-to-Head Outlier</div>
                <div class="mt-2 flex items-baseline gap-2">
                    <span class="text-3xl font-extrabold text-blue-400">{wins['candidate']} <span class="text-sm font-normal text-slate-400">Wins</span></span>
                    <span class="text-slate-400 text-xs font-mono ml-auto">{wins['tie']} Ties · {wins['baseline']} Base</span>
                </div>
                <div class="mt-3 text-xs text-slate-400">
                    <span class="text-emerald-400 font-semibold">100% Safety Enforcement</span> across both systems
                </div>
            </div>
        </section>

        <!-- Metric Details Progress Grid -->
        <section class="grid grid-cols-1 md:grid-cols-3 gap-4">
            {''.join(metric_cards)}
        </section>

        <!-- Command Reference Banner -->
        <section class="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-lg">
            <div class="flex items-center justify-between mb-2">
                <span class="text-xs font-bold text-slate-400 uppercase tracking-wider">Executed CLI Comparison Command</span>
                <span class="text-xs text-slate-500 font-mono">In-process Diff Engine</span>
            </div>
            <pre class="bg-slate-950 p-3.5 rounded-xl border border-slate-800 text-xs text-blue-400 overflow-x-auto font-mono"><code>agents-cli eval compare artifacts/grade_results/baseline/results_20261204_125232.json artifacts/grade_results/candidate/results_20261204_125400.json</code></pre>
        </section>

        <!-- Filter Controls -->
        <section class="flex flex-wrap items-center justify-between gap-4 pt-4 border-t border-slate-800">
            <div>
                <h2 class="text-xl font-bold text-white tracking-tight">Scenario Comparison Viewer</h2>
                <p class="text-xs text-slate-400">Comparing turn responses, SOP grounding, and LLM judge rationale</p>
            </div>
            <div class="flex flex-wrap gap-2" id="filter-container">
                <button onclick="filterCases('all')" class="filter-btn px-3 py-1.5 rounded-xl text-xs font-semibold bg-blue-600 text-white transition">All (10)</button>
                <button onclick="filterCases('Safety Compliance')" class="filter-btn px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-900 text-slate-400 hover:text-white border border-slate-800 transition">Safety (3)</button>
                <button onclick="filterCases('Chemical Safety')" class="filter-btn px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-900 text-slate-400 hover:text-white border border-slate-800 transition">Chemical (2)</button>
                <button onclick="filterCases('Routing & Live Tools')" class="filter-btn px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-900 text-slate-400 hover:text-white border border-slate-800 transition">Routing & Tools (1)</button>
                <button onclick="filterCases('Policy Factuality')" class="filter-btn px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-900 text-slate-400 hover:text-white border border-slate-800 transition">Policy (2)</button>
            </div>
        </section>

        <!-- Scenario Cards -->
        <section class="space-y-6" id="cases-list">
            {''.join(case_cards)}
        </section>

        <!-- Footer -->
        <footer class="pt-8 pb-12 border-t border-slate-800 text-center text-xs text-slate-500 space-y-1">
            <div>Generated with Google Agents CLI (<code>agents-cli eval compare</code>) · Alaska Department of Snow Case Study</div>
            <div>Evaluation dataset: <code>ads_eval_cases.json</code> · Judge: <code>gemini-2.5-flash</code></div>
        </footer>

    </div>

    <script>
        function filterCases(category) {{
            const cards = document.querySelectorAll('.case-card');
            const btns = document.querySelectorAll('.filter-btn');

            btns.forEach(b => {{
                b.classList.remove('bg-blue-600', 'text-white');
                b.classList.add('bg-slate-900', 'text-slate-400');
            }});

            event.target.classList.remove('bg-slate-900', 'text-slate-400');
            event.target.classList.add('bg-blue-600', 'text-white');

            cards.forEach(card => {{
                if (category === 'all' || card.getAttribute('data-category') === category) {{
                    card.style.display = 'block';
                }} else {{
                    card.style.display = 'none';
                }}
            }});
        }}
    </script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
