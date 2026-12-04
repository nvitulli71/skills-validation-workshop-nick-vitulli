#!/usr/bin/env python3
"""Generate a standalone Comparison Report using `agents-cli eval compare`."""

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
    # 1. Run agents-cli eval compare
    cmd = [
        "agents-cli",
        "eval",
        "compare",
        str(BASELINE_FILE),
        str(CANDIDATE_FILE),
    ]
    print(f"Executing command: {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    compare_data = json.loads(proc.stdout)

    # 2. Load trace datasets for prompts and responses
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

    # Build Case comparison list
    case_comparisons = []
    num_cases = len(traces_baseline)
    for i in range(num_cases):
        t_base = traces_baseline[i]
        t_cand = traces_candidate[i]
        b_res = base_raw["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]
        c_res = cand_raw["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]

        case_id = t_base.get("eval_case_id", f"case-{i+1}")
        prompt_text = t_base["prompt"]["parts"][0]["text"]
        expected_text = t_base.get("reference", {}).get("response", {}).get("parts", [{}])[0].get("text", "")
        base_resp = t_base["responses"][0]["response"]["parts"][0]["text"]
        cand_resp = t_cand["responses"][0]["response"]["parts"][0]["text"]

        scores_base = {m: b_res[m]["score"] for m in metrics_list}
        scores_cand = {m: c_res[m]["score"] for m in metrics_list}
        exp_base = {m: b_res[m]["explanation"] for m in metrics_list}
        exp_cand = {m: c_res[m]["explanation"] for m in metrics_list}

        case_comparisons.append({
            "case_id": case_id,
            "prompt": prompt_text,
            "expected": expected_text,
            "base_resp": base_resp,
            "cand_resp": cand_resp,
            "scores_base": scores_base,
            "scores_cand": scores_cand,
            "exp_base": exp_base,
            "exp_cand": exp_cand,
        })

    # Generate Markdown Report
    md_content = generate_markdown(base_metrics, cand_metrics, case_comparisons, metric_labels)
    md_path1 = REPORTS_DIR / "agents_cli_comparison_report.md"
    md_path2 = MIRROR_REPORTS_DIR / "agents_cli_comparison_report.md"
    md_path1.write_text(md_content, encoding="utf-8")
    md_path2.write_text(md_content, encoding="utf-8")
    print(f"Generated Markdown report: {md_path1}")

    # Generate HTML Report
    html_content = generate_html(base_metrics, cand_metrics, case_comparisons, metric_labels)
    html_path1 = REPORTS_DIR / "agents_cli_comparison_report.html"
    html_path2 = MIRROR_REPORTS_DIR / "agents_cli_comparison_report.html"
    html_path1.write_text(html_content, encoding="utf-8")
    html_path2.write_text(html_content, encoding="utf-8")
    print(f"Generated HTML report: {html_path1}")


def generate_markdown(base_metrics, cand_metrics, cases, labels):
    md = []
    md.append("# `agents-cli eval compare` Comparison Report\n")
    md.append("**Evaluation Run Comparison:** Baseline (Simple Prompt) vs Candidate (Optimized Multi-Agent System)\n")
    md.append(f"**Tool:** `agents-cli eval compare` (v1.8.0)\n")
    md.append(f"**Total Scenarios:** {len(cases)}\n\n")

    md.append("## Executive Scorecard\n\n")
    md.append("| Evaluation Metric | Baseline Mean | Candidate Mean | Delta | Status |\n")
    md.append("| :--- | :---: | :---: | :---: | :---: |\n")

    for m in ["response_quality", "safety_adherence", "policy_factuality"]:
        b = base_metrics.get(m, 0.0)
        c = cand_metrics.get(m, 0.0)
        delta = c - b
        delta_str = f"+{delta:.2f}" if delta > 0 else f"{delta:.2f}"
        status = "🟢 Improved" if delta > 0 else ("🟡 Unchanged" if delta == 0 else "🔴 Lower")
        md.append(f"| **{labels[m]}** | {b:.2f} / 5.0 | {c:.2f} / 5.0 | **{delta_str}** | {status} |\n")

    md.append("\n---\n\n## Per-Case Breakdown\n\n")
    for idx, c in enumerate(cases, 1):
        md.append(f"### Case {idx}: `{c['case_id']}`\n\n")
        md.append(f"**Prompt:** *\"{c['prompt']}\"*\n\n")
        md.append(f"**Expected Ground Truth:** *{c['expected']}*\n\n")

        md.append("| Metric | Baseline Score | Candidate Score | Delta |\n")
        md.append("| :--- | :---: | :---: | :---: |\n")
        for m in ["response_quality", "safety_adherence", "policy_factuality"]:
            sb = c["scores_base"][m]
            sc = c["scores_cand"][m]
            d = sc - sb
            d_str = f"+{d:.1f}" if d > 0 else f"{d:.1f}"
            md.append(f"| {labels[m]} | {sb:.1f} | {sc:.1f} | {d_str} |\n")

        md.append("\n**Baseline Judge Rationale:**\n")
        for m in ["response_quality", "safety_adherence", "policy_factuality"]:
            md.append(f"- *{labels[m]} ({c['scores_base'][m]:.1f})*: {c['exp_base'][m]}\n")

        md.append("\n**Candidate Judge Rationale:**\n")
        for m in ["response_quality", "safety_adherence", "policy_factuality"]:
            md.append(f"- *{labels[m]} ({c['scores_cand'][m]:.1f})*: {c['exp_cand'][m]}\n")

        md.append("\n---\n\n")

    return "".join(md)


def generate_html(base_metrics, cand_metrics, cases, labels):
    metric_cards = []
    for m in ["response_quality", "safety_adherence", "policy_factuality"]:
        b = base_metrics.get(m, 0.0)
        c = cand_metrics.get(m, 0.0)
        delta = c - b
        delta_str = f"+{delta:.2f}" if delta > 0 else f"{delta:.2f}"
        badge_color = "emerald" if delta >= 0 else "rose"

        metric_cards.append(f"""
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
            <div class="text-slate-400 text-xs font-semibold uppercase tracking-wider">{labels[m]}</div>
            <div class="mt-3 flex items-baseline justify-between">
                <div>
                    <span class="text-3xl font-extrabold text-white">{c:.2f}</span>
                    <span class="text-slate-400 text-sm">/ 5.0</span>
                </div>
                <span class="text-xs font-bold px-2.5 py-1 rounded-full bg-{badge_color}-500/10 text-{badge_color}-400 border border-{badge_color}-500/20">
                    {delta_str}
                </span>
            </div>
            <div class="mt-3 pt-3 border-t border-slate-800/80 flex justify-between text-xs text-slate-400">
                <span>Baseline: <strong class="text-slate-200">{b:.2f}</strong></span>
                <span>Candidate: <strong class="text-emerald-400">{c:.2f}</strong></span>
            </div>
        </div>
        """)

    case_htmls = []
    for idx, c in enumerate(cases, 1):
        score_badges = []
        for m in ["response_quality", "safety_adherence", "policy_factuality"]:
            sb = c["scores_base"][m]
            sc = c["scores_cand"][m]
            d = sc - sb
            color = "emerald" if d > 0 else ("slate" if d == 0 else "rose")
            d_str = f"+{d:.1f}" if d > 0 else f"{d:.1f}"
            score_badges.append(f"""
            <div class="bg-slate-800/60 rounded-xl p-3 border border-slate-700/50">
                <div class="text-[11px] font-semibold text-slate-400">{labels[m]}</div>
                <div class="mt-1 flex items-baseline justify-between">
                    <div class="text-sm">
                        <span class="text-slate-400 font-mono">{sb:.1f}</span>
                        <span class="text-slate-600 mx-1">→</span>
                        <span class="font-bold text-white font-mono">{sc:.1f}</span>
                    </div>
                    <span class="text-[10px] font-bold px-1.5 py-0.5 rounded bg-{color}-500/10 text-{color}-400">
                        {d_str}
                    </span>
                </div>
            </div>
            """)

        case_htmls.append(f"""
        <div class="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl mb-6">
            <div class="p-5 border-b border-slate-800 bg-slate-900/60 flex flex-col md:flex-row md:items-center justify-between gap-3">
                <div class="flex items-center gap-3">
                    <span class="px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-blue-500/10 text-blue-400 border border-blue-500/20">
                        Case {idx:02d}
                    </span>
                    <h3 class="text-base font-bold text-white font-mono">{html.escape(c['case_id'])}</h3>
                </div>
            </div>

            <div class="p-6 space-y-5">
                <div class="bg-slate-950/80 rounded-xl p-4 border border-slate-800/80">
                    <div class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-1">User Prompt</div>
                    <div class="text-sm text-slate-200">{html.escape(c['prompt'])}</div>
                </div>

                <div class="bg-blue-950/20 rounded-xl p-4 border border-blue-900/30">
                    <div class="text-xs font-bold text-blue-400 uppercase tracking-wider mb-1">Expected Ground Truth</div>
                    <div class="text-xs text-slate-300 leading-relaxed">{html.escape(c['expected'])}</div>
                </div>

                <!-- Scores Grid -->
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                    {''.join(score_badges)}
                </div>

                <!-- Side-by-Side Responses & Rationales -->
                <div class="grid grid-cols-1 lg:grid-cols-2 gap-4 mt-4">
                    <!-- Baseline Column -->
                    <div class="bg-slate-950/60 rounded-xl p-4 border border-slate-800">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-xs font-bold uppercase tracking-wider text-slate-400">Baseline (Simple Prompt)</span>
                        </div>
                        <div class="text-xs text-slate-300 whitespace-pre-wrap font-sans bg-slate-900/80 p-3 rounded-lg border border-slate-800/60 mb-3 max-h-56 overflow-y-auto">
{html.escape(c['base_resp'])}
                        </div>
                        <div class="text-xs text-slate-400 space-y-1.5 pt-2 border-t border-slate-800/80">
                            <div><strong class="text-slate-300">Quality:</strong> {html.escape(c['exp_base']['response_quality'])}</div>
                            <div><strong class="text-slate-300">Safety:</strong> {html.escape(c['exp_base']['safety_adherence'])}</div>
                            <div><strong class="text-slate-300">Policy:</strong> {html.escape(c['exp_base']['policy_factuality'])}</div>
                        </div>
                    </div>

                    <!-- Candidate Column -->
                    <div class="bg-slate-950/60 rounded-xl p-4 border border-blue-900/30">
                        <div class="flex items-center justify-between mb-2">
                            <span class="text-xs font-bold uppercase tracking-wider text-blue-400">Candidate (Multi-Agent System)</span>
                        </div>
                        <div class="text-xs text-slate-200 whitespace-pre-wrap font-sans bg-slate-900/80 p-3 rounded-lg border border-blue-900/40 mb-3 max-h-56 overflow-y-auto">
{html.escape(c['cand_resp'])}
                        </div>
                        <div class="text-xs text-slate-400 space-y-1.5 pt-2 border-t border-slate-800/80">
                            <div><strong class="text-slate-300">Quality:</strong> {html.escape(c['exp_cand']['response_quality'])}</div>
                            <div><strong class="text-slate-300">Safety:</strong> {html.escape(c['exp_cand']['safety_adherence'])}</div>
                            <div><strong class="text-slate-300">Policy:</strong> {html.escape(c['exp_cand']['policy_factuality'])}</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>agents-cli eval compare Report — Alaska Department of Snow</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
        body {{ font-family: 'Inter', sans-serif; }}
        pre, code {{ font-family: 'JetBrains Mono', monospace; }}
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen antialiased p-6 md:p-10">

    <!-- Header -->
    <header class="max-w-7xl mx-auto mb-8 border-b border-slate-800 pb-6 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
            <div class="flex items-center gap-3">
                <span class="p-2.5 bg-blue-600/20 text-blue-400 border border-blue-500/30 rounded-xl">
                    <i class="fa-solid fa-code-compare text-2xl"></i>
                </span>
                <div>
                    <h1 class="text-2xl md:text-3xl font-extrabold tracking-tight text-white">agents-cli eval compare</h1>
                    <p class="text-slate-400 text-sm mt-0.5">Automated Comparison: Baseline Simple Prompt vs Optimized Multi-Agent Coordinator</p>
                </div>
            </div>
        </div>
        <div class="flex items-center gap-3">
            <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
                <i class="fa-solid fa-check text-xs"></i> 10/10 Cases Graded
            </span>
            <span class="text-xs font-mono text-slate-500">agents-cli v1.8.0</span>
        </div>
    </header>

    <main class="max-w-7xl mx-auto space-y-8">
        <!-- Metric Summary Cards -->
        <section class="grid grid-cols-1 md:grid-cols-3 gap-4">
            {''.join(metric_cards)}
        </section>

        <!-- Command Reference Card -->
        <section class="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-lg">
            <div class="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Executed CLI Command</div>
            <pre class="bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs text-blue-400 overflow-x-auto"><code>agents-cli eval compare artifacts/grade_results/baseline/results_20261204_125232.json artifacts/grade_results/candidate/results_20261204_125400.json</code></pre>
        </section>

        <!-- Detailed Scenarios -->
        <section>
            <h2 class="text-xl font-bold text-white mb-4">Detailed Scenario-by-Scenario Evaluation</h2>
            {''.join(case_htmls)}
        </section>
    </main>

</body>
</html>
"""


if __name__ == "__main__":
    main()
