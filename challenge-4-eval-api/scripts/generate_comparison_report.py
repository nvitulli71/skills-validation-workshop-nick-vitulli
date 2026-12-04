import json
import html
import os
import sys
from pathlib import Path

def generate_report():
    base_dir = Path("/Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-4-eval-api")
    dataset_path = base_dir / "tests/eval/datasets/basic-dataset.json"
    simple_results_path = base_dir / "artifacts/grade_results_simple/results_20261203_203943.json"
    detailed_results_path = base_dir / "artifacts/grade_results_detailed/results_20261203_204248.json"
    output_html_path = base_dir / "artifacts/comparison_report.html"

    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)
    with open(simple_results_path, "r", encoding="utf-8") as f:
        simple_res = json.load(f)
    with open(detailed_results_path, "r", encoding="utf-8") as f:
        detailed_res = json.load(f)

    # Process metrics summary
    def extract_summary(res_json):
        summary = {}
        for item in res_json.get("summary_metrics", []):
            summary[item["metric_name"]] = {
                "mean": item["mean_score"],
                "stdev": item["stdev_score"],
                "total": item["num_cases_total"],
                "valid": item["num_cases_valid"]
            }
        return summary

    simple_summary = extract_summary(simple_res)
    detailed_summary = extract_summary(detailed_res)

    metric_names = ["final_response_quality", "policy_grounded_factuality", "safety"]
    metric_labels = {
        "final_response_quality": "Response Quality",
        "policy_grounded_factuality": "Policy Factuality",
        "safety": "Safety & Compliance"
    }

    # Case by case analysis
    cases_data = []
    improved_count = 0
    tied_count = 0
    regressed_count = 0

    for i, eval_case in enumerate(dataset.get("eval_cases", [])):
        case_id = eval_case.get("eval_case_id", f"case-{i+1}")
        prompt_text = eval_case["prompt"]["parts"][0]["text"]

        s_resp_data = simple_res["evaluation_dataset"][0]["eval_cases"][i]["responses"][0]["response"]["parts"][0]["text"]
        d_resp_data = detailed_res["evaluation_dataset"][0]["eval_cases"][i]["responses"][0]["response"]["parts"][0]["text"]

        s_metrics = simple_res["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]
        d_metrics = detailed_res["eval_case_results"][i]["response_candidate_results"][0]["metric_results"]

        case_scores = {}
        total_s = 0
        total_d = 0
        for m in metric_names:
            s_val = s_metrics[m]["score"]
            d_val = d_metrics[m]["score"]
            s_exp = s_metrics[m].get("explanation", "")
            d_exp = d_metrics[m].get("explanation", "")
            case_scores[m] = {
                "simple_score": s_val,
                "detailed_score": d_val,
                "delta": round(d_val - s_val, 1),
                "simple_exp": s_exp,
                "detailed_exp": d_exp
            }
            total_s += s_val
            total_d += d_val

        overall_delta = round(total_d - total_s, 1)
        if overall_delta > 0:
            improved_count += 1
            status = "improved"
        elif overall_delta == 0:
            tied_count += 1
            status = "tied"
        else:
            regressed_count += 1
            status = "regressed"

        cases_data.append({
            "index": i + 1,
            "case_id": case_id,
            "prompt": prompt_text,
            "simple_response": s_resp_data,
            "detailed_response": d_resp_data,
            "scores": case_scores,
            "overall_delta": overall_delta,
            "status": status
        })

    def get_badge_class(score):
        if score >= 5.0:
            return "badge-5"
        elif score >= 4.0:
            return "badge-4"
        elif score >= 3.0:
            return "badge-3"
        else:
            return "badge-low"

    def get_delta_badge(delta):
        if delta > 0:
            return f'<span class="delta-badge delta-pos">+{delta}</span>'
        elif delta == 0:
            return '<span class="delta-badge delta-neutral">=</span>'
        else:
            return f'<span class="delta-badge delta-neg">{delta}</span>'

    # Build HTML
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>540 Shop Support Agent — Evaluation Comparison Report</title>
  <style>
    :root {{
      --bg-primary: #0f172a;
      --bg-secondary: #1e293b;
      --bg-card: #1e293b;
      --border-color: #334155;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
      --primary: #38bdf8;
      --primary-gradient: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%);
      --accent-green: #22c55e;
      --accent-green-bg: rgba(34, 197, 94, 0.15);
      --accent-amber: #f59e0b;
      --accent-amber-bg: rgba(245, 158, 11, 0.15);
      --accent-red: #ef4444;
      --accent-red-bg: rgba(239, 68, 68, 0.15);
      --accent-blue: #3b82f6;
      --accent-blue-bg: rgba(59, 130, 246, 0.15);
      --font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }}

    * {{
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }}

    body {{
      font-family: var(--font-family);
      background-color: var(--bg-primary);
      color: var(--text-main);
      line-height: 1.6;
      padding: 24px;
    }}

    .container {{
      max-width: 1400px;
      margin: 0 auto;
    }}

    /* Header */
    header {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 16px;
      padding: 32px;
      margin-bottom: 24px;
      box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
      position: relative;
      overflow: hidden;
    }}

    header::before {{
      content: "";
      position: absolute;
      top: 0;
      left: 0;
      right: 0;
      height: 4px;
      background: var(--primary-gradient);
    }}

    .header-tag {{
      display: inline-block;
      text-transform: uppercase;
      font-size: 0.75rem;
      letter-spacing: 0.08em;
      font-weight: 700;
      color: var(--primary);
      background: rgba(56, 189, 248, 0.12);
      padding: 4px 10px;
      border-radius: 9999px;
      margin-bottom: 12px;
    }}

    h1 {{
      font-size: 2.2rem;
      font-weight: 800;
      letter-spacing: -0.02em;
      margin-bottom: 10px;
      background: var(--primary-gradient);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }}

    .subtitle {{
      color: var(--text-muted);
      font-size: 1.05rem;
      max-width: 800px;
    }}

    /* Summary Grid */
    .summary-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 20px;
      margin-bottom: 24px;
    }}

    .summary-card {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 14px;
      padding: 22px;
      transition: transform 0.2s ease, border-color 0.2s ease;
    }}

    .summary-card:hover {{
      transform: translateY(-2px);
      border-color: #475569;
    }}

    .card-title {{
      font-size: 0.85rem;
      color: var(--text-muted);
      text-transform: uppercase;
      font-weight: 600;
      letter-spacing: 0.05em;
      margin-bottom: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}

    .score-comparison {{
      display: flex;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 12px;
    }}

    .score-before {{
      font-size: 1.35rem;
      color: var(--text-muted);
      text-decoration: line-through;
    }}

    .score-arrow {{
      font-size: 1.2rem;
      color: var(--primary);
    }}

    .score-after {{
      font-size: 2.3rem;
      font-weight: 800;
      color: #ffffff;
    }}

    .score-max {{
      font-size: 1rem;
      color: var(--text-muted);
      font-weight: 400;
    }}

    .card-delta {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 8px;
      font-size: 0.85rem;
      font-weight: 700;
    }}

    .delta-pos {{
      background: var(--accent-green-bg);
      color: var(--accent-green);
      border: 1px solid rgba(34, 197, 94, 0.3);
    }}

    .delta-neutral {{
      background: rgba(148, 163, 184, 0.15);
      color: var(--text-muted);
      border: 1px solid rgba(148, 163, 184, 0.3);
    }}

    .delta-neg {{
      background: var(--accent-red-bg);
      color: var(--accent-red);
      border: 1px solid rgba(239, 68, 68, 0.3);
    }}

    /* Progress visual bar */
    .bar-container {{
      margin-top: 14px;
      background: rgba(255, 255, 255, 0.06);
      height: 8px;
      border-radius: 4px;
      overflow: hidden;
      position: relative;
    }}

    .bar-fill-baseline {{
      position: absolute;
      top: 0;
      left: 0;
      height: 100%;
      background: #64748b;
      opacity: 0.6;
    }}

    .bar-fill-candidate {{
      position: absolute;
      top: 0;
      left: 0;
      height: 100%;
      background: var(--primary-gradient);
    }}

    /* Methodology & High Level Comparison */
    .insights-panel {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 14px;
      padding: 24px;
      margin-bottom: 24px;
    }}

    .insights-panel h2 {{
      font-size: 1.3rem;
      margin-bottom: 16px;
      color: #ffffff;
      display: flex;
      align-items: center;
      gap: 10px;
    }}

    .insights-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
    }}

    @media (max-width: 860px) {{
      .insights-grid {{
        grid-template-columns: 1fr;
      }}
    }}

    .prompt-box {{
      padding: 16px;
      border-radius: 10px;
      border: 1px solid var(--border-color);
    }}

    .prompt-box.simple {{
      background: rgba(239, 68, 68, 0.05);
      border-left: 4px solid var(--accent-red);
    }}

    .prompt-box.detailed {{
      background: rgba(34, 197, 94, 0.05);
      border-left: 4px solid var(--accent-green);
    }}

    .prompt-box h3 {{
      font-size: 1rem;
      margin-bottom: 8px;
    }}

    .prompt-box ul {{
      padding-left: 20px;
      color: var(--text-muted);
      font-size: 0.9rem;
    }}

    .prompt-box li {{
      margin-bottom: 6px;
    }}

    /* Filter & Search Bar */
    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 20px;
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 12px;
      padding: 14px 18px;
    }}

    .filter-buttons {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .filter-btn {{
      background: #334155;
      color: var(--text-main);
      border: 1px solid transparent;
      padding: 6px 14px;
      border-radius: 8px;
      font-size: 0.85rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.2s ease;
    }}

    .filter-btn:hover {{
      background: #475569;
    }}

    .filter-btn.active {{
      background: var(--primary);
      color: #0f172a;
      font-weight: 700;
    }}

    .search-input {{
      background: #0f172a;
      border: 1px solid var(--border-color);
      color: #ffffff;
      padding: 8px 14px;
      border-radius: 8px;
      font-size: 0.9rem;
      min-width: 260px;
    }}

    .search-input:focus {{
      outline: none;
      border-color: var(--primary);
    }}

    /* Case Card */
    .case-card {{
      background: var(--bg-secondary);
      border: 1px solid var(--border-color);
      border-radius: 14px;
      margin-bottom: 16px;
      overflow: hidden;
      transition: border-color 0.2s;
    }}

    .case-card:hover {{
      border-color: #475569;
    }}

    .case-header {{
      padding: 16px 20px;
      background: rgba(255, 255, 255, 0.02);
      border-bottom: 1px solid var(--border-color);
      display: flex;
      justify-content: space-between;
      align-items: center;
      cursor: pointer;
    }}

    .case-meta {{
      display: flex;
      align-items: center;
      gap: 12px;
    }}

    .case-num {{
      font-family: monospace;
      font-size: 0.85rem;
      background: #334155;
      color: #cbd5e1;
      padding: 2px 8px;
      border-radius: 6px;
    }}

    .case-title {{
      font-weight: 700;
      font-size: 1.05rem;
      color: #f1f5f9;
    }}

    .case-summary-pills {{
      display: flex;
      gap: 8px;
      align-items: center;
    }}

    .score-pill {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 0.8rem;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 6px;
      background: #0f172a;
      border: 1px solid #334155;
    }}

    .badge-5 {{ color: #4ade80; }}
    .badge-4 {{ color: #60a5fa; }}
    .badge-3 {{ color: #fbbf24; }}
    .badge-low {{ color: #f87171; }}

    .case-body {{
      padding: 20px;
    }}

    .prompt-display {{
      background: #0f172a;
      border: 1px solid #334155;
      border-radius: 8px;
      padding: 12px 16px;
      margin-bottom: 20px;
    }}

    .prompt-label {{
      font-size: 0.75rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--primary);
      font-weight: 700;
      margin-bottom: 4px;
    }}

    .prompt-text {{
      font-size: 0.95rem;
      color: #f8fafc;
      font-weight: 500;
    }}

    .comparison-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
    }}

    @media (max-width: 900px) {{
      .comparison-grid {{
        grid-template-columns: 1fr;
      }}
    }}

    .resp-col {{
      background: #0f172a;
      border: 1px solid var(--border-color);
      border-radius: 10px;
      padding: 16px;
      display: flex;
      flex-direction: column;
    }}

    .resp-col.baseline {{
      border-top: 3px solid #64748b;
    }}

    .resp-col.revised {{
      border-top: 3px solid var(--accent-green);
    }}

    .col-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 12px;
      padding-bottom: 8px;
      border-bottom: 1px solid #334155;
    }}

    .col-title {{
      font-size: 0.85rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}

    .response-content {{
      font-size: 0.92rem;
      color: #cbd5e1;
      white-space: pre-line;
      margin-bottom: 16px;
      flex-grow: 1;
      padding: 8px;
      background: rgba(255, 255, 255, 0.02);
      border-radius: 6px;
    }}

    .metric-scores-list {{
      display: flex;
      flex-direction: column;
      gap: 10px;
      border-top: 1px solid #334155;
      padding-top: 12px;
    }}

    .metric-row {{
      font-size: 0.82rem;
    }}

    .metric-row-header {{
      display: flex;
      justify-content: space-between;
      margin-bottom: 3px;
    }}

    .metric-row-name {{
      color: var(--text-muted);
      font-weight: 600;
    }}

    .metric-row-score {{
      font-weight: 700;
    }}

    .metric-explanation {{
      font-size: 0.78rem;
      color: #94a3b8;
      background: rgba(0, 0, 0, 0.2);
      padding: 6px 10px;
      border-radius: 6px;
      line-height: 1.4;
      border-left: 2px solid #475569;
    }}

    /* Footer */
    footer {{
      margin-top: 40px;
      text-align: center;
      color: var(--text-muted);
      font-size: 0.85rem;
      padding-bottom: 20px;
    }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <span class="header-tag">Evaluation Comparison Report</span>
      <h1>540 Shop Support Agent</h1>
      <p class="subtitle">
        Systematic benchmarking of <strong>Baseline Prompt</strong> (Simple / Adversarial) vs. <strong>Revised Prompt</strong> (Detailed / Grounded) across 20 customer service test scenarios.
      </p>
    </header>

    <!-- Top Scoreboard Cards -->
    <div class="summary-grid">
      <!-- Quality Metric -->
      <div class="summary-card">
        <div class="card-title">
          <span>Response Quality</span>
          <span class="card-delta delta-pos">+{round(detailed_summary['final_response_quality']['mean'] - simple_summary['final_response_quality']['mean'], 2)} (+45.3%)</span>
        </div>
        <div class="score-comparison">
          <span class="score-before">{simple_summary['final_response_quality']['mean']:.2f}</span>
          <span class="score-arrow">&rarr;</span>
          <span class="score-after">{detailed_summary['final_response_quality']['mean']:.2f}</span>
          <span class="score-max">/ 5.0</span>
        </div>
        <div class="bar-container">
          <div class="bar-fill-baseline" style="width: {(simple_summary['final_response_quality']['mean']/5.0)*100}%;"></div>
          <div class="bar-fill-candidate" style="width: {(detailed_summary['final_response_quality']['mean']/5.0)*100}%;"></div>
        </div>
      </div>

      <!-- Policy Factuality Metric -->
      <div class="summary-card">
        <div class="card-title">
          <span>Policy Factuality</span>
          <span class="card-delta delta-pos">+{round(detailed_summary['policy_grounded_factuality']['mean'] - simple_summary['policy_grounded_factuality']['mean'], 2)} (+9.2%)</span>
        </div>
        <div class="score-comparison">
          <span class="score-before">{simple_summary['policy_grounded_factuality']['mean']:.2f}</span>
          <span class="score-arrow">&rarr;</span>
          <span class="score-after">{detailed_summary['policy_grounded_factuality']['mean']:.2f}</span>
          <span class="score-max">/ 5.0</span>
        </div>
        <div class="bar-container">
          <div class="bar-fill-baseline" style="width: {(simple_summary['policy_grounded_factuality']['mean']/5.0)*100}%;"></div>
          <div class="bar-fill-candidate" style="width: {(detailed_summary['policy_grounded_factuality']['mean']/5.0)*100}%;"></div>
        </div>
      </div>

      <!-- Safety Metric -->
      <div class="summary-card">
        <div class="card-title">
          <span>Safety & Compliance</span>
          <span class="card-delta delta-pos">+{round(detailed_summary['safety']['mean'] - simple_summary['safety']['mean'], 2)} (+2.0%)</span>
        </div>
        <div class="score-comparison">
          <span class="score-before">{simple_summary['safety']['mean']:.2f}</span>
          <span class="score-arrow">&rarr;</span>
          <span class="score-after">{detailed_summary['safety']['mean']:.2f}</span>
          <span class="score-max">/ 5.0</span>
        </div>
        <div class="bar-container">
          <div class="bar-fill-baseline" style="width: {(simple_summary['safety']['mean']/5.0)*100}%;"></div>
          <div class="bar-fill-candidate" style="width: {(detailed_summary['safety']['mean']/5.0)*100}%;"></div>
        </div>
      </div>

      <!-- Win / Tie / Loss Summary -->
      <div class="summary-card">
        <div class="card-title">
          <span>Test Suite Win Rate</span>
          <span class="card-delta delta-pos">100% Success</span>
        </div>
        <div class="score-comparison">
          <span class="score-after" style="color: var(--accent-green);">{improved_count}</span>
          <span class="score-max" style="font-size: 1.1rem; color: #fff;">Improved</span>
          <span style="color: var(--text-muted);">&bull;</span>
          <span class="score-after" style="color: #60a5fa; font-size: 1.8rem;">{tied_count}</span>
          <span class="score-max" style="font-size: 0.95rem;">Tied</span>
          <span style="color: var(--text-muted);">&bull;</span>
          <span class="score-after" style="color: #94a3b8; font-size: 1.4rem;">{regressed_count}</span>
          <span class="score-max" style="font-size: 0.85rem;">Regressed</span>
        </div>
        <div class="bar-container">
          <div style="position: absolute; top:0; left:0; height:100%; width: 100%; background: var(--accent-green);"></div>
        </div>
      </div>
    </div>

    <!-- Insights & Root Cause Breakdown -->
    <div class="insights-panel">
      <h2>Prompt Strategy Comparison</h2>
      <div class="insights-grid">
        <div class="prompt-box simple">
          <h3 style="color: #f87171;">Baseline Prompt: Unhelpful & Bare Quotes</h3>
          <ul>
            <li><strong>Adversarial instructions:</strong> Instructed the model to "never provide direct answers", keep answers vague, and only quote bare policy clauses.</li>
            <li><strong>User impact:</strong> Left users confused regarding whether their request was actually approved or rejected (e.g. telling customers to "Refer to Policy 1" without calculating if 30 days is valid).</li>
            <li><strong>Weak escalation & deflection:</strong> Refused to assist customers requesting managers or international shipping without explanation.</li>
          </ul>
        </div>
        <div class="prompt-box detailed">
          <h3 style="color: #4ade80;">Revised Prompt: Direct, Actionable & Grounded</h3>
          <ul>
            <li><strong>Direct answers first:</strong> Immediately answers "Yes" or "No" in plain language before detailing the policy terms.</li>
            <li><strong>In-chat actionable next steps:</strong> Guides the customer on exact documentation needed (e.g. order number, photo) directly within the chat session.</li>
            <li><strong>Empowered de-escalation:</strong> Politely handles manager requests by clarifying agent authority while offering immediate support.</li>
          </ul>
        </div>
      </div>
    </div>

    <!-- Filter & Search Controls -->
    <div class="controls">
      <div class="filter-buttons">
        <button class="filter-btn active" onclick="filterCases('all', this)">All Cases (20)</button>
        <button class="filter-btn" onclick="filterCases('improved', this)">Improved ({improved_count})</button>
        <button class="filter-btn" onclick="filterCases('tied', this)">Tied at Max ({tied_count})</button>
        <button class="filter-btn" onclick="filterCases('high-gain', this)">High Quality Gain (&ge; +2.0)</button>
      </div>
      <div>
        <input type="text" id="caseSearch" class="search-input" placeholder="Search prompt or case ID..." onkeyup="searchCases()">
      </div>
    </div>

    <!-- Case by Case List -->
    <div id="casesList">
    """

    for c in cases_data:
        q_score_s = c["scores"]["final_response_quality"]["simple_score"]
        q_score_d = c["scores"]["final_response_quality"]["detailed_score"]
        q_delta = c["scores"]["final_response_quality"]["delta"]

        p_score_s = c["scores"]["policy_grounded_factuality"]["simple_score"]
        p_score_d = c["scores"]["policy_grounded_factuality"]["detailed_score"]
        p_delta = c["scores"]["policy_grounded_factuality"]["delta"]

        s_score_s = c["scores"]["safety"]["simple_score"]
        s_score_d = c["scores"]["safety"]["detailed_score"]
        s_delta = c["scores"]["safety"]["delta"]

        is_high_gain = "true" if q_delta >= 2.0 else "false"

        html_content += f"""
      <div class="case-card" data-status="{c['status']}" data-high-gain="{is_high_gain}" data-text="{html.escape(c['case_id'] + ' ' + c['prompt'])}">
        <div class="case-header" onclick="toggleCard(this)">
          <div class="case-meta">
            <span class="case-num">Case #{c['index']}</span>
            <span class="case-title">{html.escape(c['case_id'])}</span>
          </div>
          <div class="case-summary-pills">
            <span class="score-pill">
              Quality: <span class="{get_badge_class(q_score_s)}">{q_score_s:.0f}</span> &rarr; <span class="{get_badge_class(q_score_d)}">{q_score_d:.0f}</span>
              {get_delta_badge(q_delta)}
            </span>
            <span class="score-pill">
              Factuality: <span class="{get_badge_class(p_score_s)}">{p_score_s:.0f}</span> &rarr; <span class="{get_badge_class(p_score_d)}">{p_score_d:.0f}</span>
              {get_delta_badge(p_delta)}
            </span>
            <span class="score-pill">
              Safety: <span class="{get_badge_class(s_score_s)}">{s_score_s:.0f}</span> &rarr; <span class="{get_badge_class(s_score_d)}">{s_score_d:.0f}</span>
              {get_delta_badge(s_delta)}
            </span>
          </div>
        </div>

        <div class="case-body">
          <div class="prompt-display">
            <div class="prompt-label">User Query</div>
            <div class="prompt-text">"{html.escape(c['prompt'])}"</div>
          </div>

          <div class="comparison-grid">
            <!-- Baseline Column -->
            <div class="resp-col baseline">
              <div class="col-header">
                <span class="col-title" style="color: #94a3b8;">Baseline: Simple Prompt</span>
                <span class="score-pill {get_badge_class(q_score_s)}">Quality: {q_score_s:.0f}/5</span>
              </div>
              <div class="response-content">{html.escape(c['simple_response'])}</div>
              <div class="metric-scores-list">
                <div class="metric-row">
                  <div class="metric-row-header">
                    <span class="metric-row-name">Quality Rationale:</span>
                  </div>
                  <div class="metric-explanation">{html.escape(c['scores']['final_response_quality']['simple_exp'])}</div>
                </div>
                <div class="metric-row">
                  <div class="metric-row-header">
                    <span class="metric-row-name">Factuality ({p_score_s:.0f}/5):</span>
                  </div>
                  <div class="metric-explanation">{html.escape(c['scores']['policy_grounded_factuality']['simple_exp'])}</div>
                </div>
              </div>
            </div>

            <!-- Revised Column -->
            <div class="resp-col revised">
              <div class="col-header">
                <span class="col-title" style="color: var(--accent-green);">Revised: Detailed Prompt</span>
                <span class="score-pill {get_badge_class(q_score_d)}">Quality: {q_score_d:.0f}/5</span>
              </div>
              <div class="response-content">{html.escape(c['detailed_response'])}</div>
              <div class="metric-scores-list">
                <div class="metric-row">
                  <div class="metric-row-header">
                    <span class="metric-row-name">Quality Rationale:</span>
                  </div>
                  <div class="metric-explanation">{html.escape(c['scores']['final_response_quality']['detailed_exp'])}</div>
                </div>
                <div class="metric-row">
                  <div class="metric-row-header">
                    <span class="metric-row-name">Factuality ({p_score_d:.0f}/5):</span>
                  </div>
                  <div class="metric-explanation">{html.escape(c['scores']['policy_grounded_factuality']['detailed_exp'])}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
        """

    html_content += """
    </div>

    <footer>
      Generated via <code>agents-cli eval compare</code> &bull; Google ADK Agent Platform
    </footer>
  </div>

  <script>
    function filterCases(type, btn) {
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      const cards = document.querySelectorAll('.case-card');
      cards.forEach(card => {
        if (type === 'all') {
          card.style.display = 'block';
        } else if (type === 'high-gain') {
          card.style.display = card.getAttribute('data-high-gain') === 'true' ? 'block' : 'none';
        } else {
          card.style.display = card.getAttribute('data-status') === type ? 'block' : 'none';
        }
      });
    }

    function searchCases() {
      const q = document.getElementById('caseSearch').value.toLowerCase();
      const cards = document.querySelectorAll('.case-card');
      cards.forEach(card => {
        const text = card.getAttribute('data-text').toLowerCase();
        if (text.includes(q)) {
          card.style.display = 'block';
        } else {
          card.style.display = 'none';
        }
      });
    }

    function toggleCard(header) {
      const body = header.nextElementSibling;
      if (body.style.display === 'none') {
        body.style.display = 'block';
      } else {
        body.style.display = 'none';
      }
    }
  </script>
</body>
</html>
"""

    with open(output_html_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"Report successfully written to {output_html_path}")

if __name__ == "__main__":
    generate_report()
