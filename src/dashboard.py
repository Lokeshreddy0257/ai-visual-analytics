"""HTML dashboard builder using Jinja2 + embedded Plotly JSON."""

from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime
import plotly.graph_objects as go
from jinja2 import Template

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>AI Visual Analytics — {{ dataset_name }}</title>
  <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap" rel="stylesheet"/>
  <style>
    :root {
      --bg: #0d0d1a;
      --surface: #1a1a2e;
      --card: #16213e;
      --accent: #e94560;
      --accent2: #0f3460;
      --text: #e0e0e0;
      --muted: #888;
      --border: #2a2a4a;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: var(--bg); color: var(--text); font-family: 'Inter', sans-serif; }

    /* Header */
    .header {
      background: linear-gradient(135deg, #0f3460 0%, #1a1a2e 50%, #e94560 100%);
      padding: 48px 40px 40px;
      text-align: center;
      border-bottom: 2px solid var(--accent);
    }
    .header h1 { font-size: 2.4rem; font-weight: 700; letter-spacing: -1px; }
    .header h1 span { color: var(--accent); }
    .header p { margin-top: 8px; color: #b0b0c0; font-size: 1rem; }
    .header .badge {
      display: inline-block; margin-top: 16px;
      background: rgba(233,69,96,0.15); border: 1px solid var(--accent);
      border-radius: 20px; padding: 4px 16px; font-size: 0.8rem; color: var(--accent);
    }

    /* Stats bar */
    .stats-bar {
      display: flex; justify-content: center; gap: 40px;
      background: var(--surface); border-bottom: 1px solid var(--border);
      padding: 24px 40px; flex-wrap: wrap;
    }
    .stat { text-align: center; }
    .stat-value { font-size: 2rem; font-weight: 700; color: var(--accent); }
    .stat-label { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }

    /* Summary */
    .summary-section {
      max-width: 1200px; margin: 40px auto; padding: 0 24px;
    }
    .summary-card {
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 16px; padding: 32px; margin-bottom: 32px;
    }
    .summary-card h2 { font-size: 1.3rem; color: var(--accent); margin-bottom: 16px; }
    .summary-card p { line-height: 1.7; color: #c0c0d0; }
    .insights-list { list-style: none; }
    .insights-list li {
      padding: 10px 0; border-bottom: 1px solid var(--border);
      color: #c0c0d0; line-height: 1.6;
    }
    .insights-list li:last-child { border-bottom: none; }
    .insights-list li::before { content: "▸ "; color: var(--accent); font-weight: 700; }

    /* Charts grid */
    .charts-section { max-width: 1400px; margin: 0 auto; padding: 0 24px 60px; }
    .section-title {
      font-size: 1.5rem; font-weight: 700; color: var(--text);
      margin-bottom: 24px; padding-bottom: 12px;
      border-bottom: 2px solid var(--accent);
    }
    .charts-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(600px, 1fr));
      gap: 24px;
    }
    .chart-card {
      background: var(--card); border: 1px solid var(--border);
      border-radius: 16px; overflow: hidden;
      transition: transform 0.2s, box-shadow 0.2s;
    }
    .chart-card:hover {
      transform: translateY(-4px);
      box-shadow: 0 12px 40px rgba(233,69,96,0.15);
    }
    .chart-card.wide { grid-column: 1 / -1; }
    .chart-header { padding: 20px 24px 0; }
    .chart-header h3 { font-size: 1rem; font-weight: 600; color: var(--text); }
    .chart-insight {
      padding: 8px 24px 16px;
      font-size: 0.82rem; color: var(--muted); line-height: 1.5;
      font-style: italic;
    }
    .chart-body { padding: 0 8px 8px; }

    /* Overview chart */
    .overview-card {
      background: var(--card); border: 1px solid var(--border);
      border-radius: 16px; overflow: hidden; margin-bottom: 24px;
    }

    /* Footer */
    .footer {
      text-align: center; padding: 24px;
      color: var(--muted); font-size: 0.8rem;
      border-top: 1px solid var(--border);
    }
    .footer a { color: var(--accent); text-decoration: none; }
  </style>
</head>
<body>

<div class="header">
  <h1>AI <span>Visual</span> Analytics</h1>
  <p>Powered by Claude AI + Plotly &nbsp;|&nbsp; {{ dataset_name }}</p>
  <div class="badge">Generated {{ generated_at }}</div>
</div>

<div class="stats-bar">
  <div class="stat">
    <div class="stat-value">{{ stats.rows }}</div>
    <div class="stat-label">Rows</div>
  </div>
  <div class="stat">
    <div class="stat-value">{{ stats.cols }}</div>
    <div class="stat-label">Columns</div>
  </div>
  <div class="stat">
    <div class="stat-value">{{ stats.numeric }}</div>
    <div class="stat-label">Numeric</div>
  </div>
  <div class="stat">
    <div class="stat-value">{{ stats.categorical }}</div>
    <div class="stat-label">Categorical</div>
  </div>
  <div class="stat">
    <div class="stat-value">{{ stats.charts }}</div>
    <div class="stat-label">Charts</div>
  </div>
</div>

<div class="summary-section">
  <div class="summary-card">
    <h2>Dataset Summary</h2>
    <p>{{ dataset_summary }}</p>
  </div>
  <div class="summary-card">
    <h2>Key Insights</h2>
    <ul class="insights-list">
      {% for ins in key_insights %}
      <li>{{ ins }}</li>
      {% endfor %}
    </ul>
  </div>
</div>

{% if overview_json %}
<div class="charts-section">
  <div class="section-title">Dataset Overview</div>
  <div class="overview-card">
    <div id="overview-chart"></div>
  </div>
</div>
{% endif %}

<div class="charts-section">
  <div class="section-title">AI-Recommended Charts</div>
  <div class="charts-grid">
    {% for chart in charts %}
    <div class="chart-card {% if chart.wide %}wide{% endif %}">
      <div class="chart-header">
        <h3>{{ chart.title }}</h3>
      </div>
      <div class="chart-insight">{{ chart.insight }}</div>
      <div class="chart-body">
        <div id="chart-{{ loop.index }}"></div>
      </div>
    </div>
    {% endfor %}
  </div>
</div>

<div class="footer">
  Built with <a href="https://github.com/Lokeshreddy0257/ai-visual-analytics">AI Visual Analytics</a>
  &nbsp;·&nbsp; Powered by Claude AI &nbsp;·&nbsp; {{ generated_at }}
</div>

<script>
{% if overview_json %}
Plotly.newPlot('overview-chart', {{ overview_json }}.data, {{ overview_json }}.layout,
  {responsive: true, displayModeBar: false});
{% endif %}

{% for chart in charts %}
Plotly.newPlot('chart-{{ loop.index }}', {{ chart.json }}.data, {{ chart.json }}.layout,
  {responsive: true, displayModeBar: true, displaylogo: false,
   modeBarButtonsToRemove: ['lasso2d','select2d']});
{% endfor %}
</script>
</body>
</html>
"""


def build_dashboard(
    dataset_name: str,
    analysis: dict,
    charts: list[dict],          # [{title, insight, fig, wide}]
    overview_fig: go.Figure | None,
    profile: dict,
    output_path: str,
) -> str:
    """Render the HTML dashboard and write to output_path."""

    def fig_to_json(fig):
        return json.loads(fig.to_json())

    chart_data = []
    for c in charts:
        if c["fig"] is None:
            continue
        chart_data.append({
            "title": c["title"],
            "insight": c["insight"],
            "json": json.dumps(fig_to_json(c["fig"])),
            "wide": c.get("wide", False),
        })

    overview_json = json.dumps(fig_to_json(overview_fig)) if overview_fig else None

    tmpl = Template(TEMPLATE)
    html = tmpl.render(
        dataset_name=Path(dataset_name).name,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        stats={
            "rows": f"{profile['rows']:,}",
            "cols": profile["cols"],
            "numeric": len(profile["numeric_cols"]),
            "categorical": len(profile["categorical_cols"]),
            "charts": len(chart_data),
        },
        dataset_summary=analysis.get("dataset_summary", ""),
        key_insights=analysis.get("key_insights", []),
        charts=chart_data,
        overview_json=overview_json,
    )

    Path(output_path).write_text(html, encoding="utf-8")
    return output_path
