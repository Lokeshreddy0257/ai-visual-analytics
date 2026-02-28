"""Claude-powered dataset analysis and insight generation."""

from __future__ import annotations
import json
import anthropic
from rich.console import Console

console = Console()
MODEL = "claude-sonnet-4-6"


def analyze_dataset(profile: dict, api_key: str) -> dict:
    """
    Ask Claude to analyze the dataset profile and return:
      - dataset_summary: 2-3 sentence overview
      - key_insights: list of 5-7 bullet insights
      - chart_recommendations: ordered list of chart dicts {chart_type, x, y, color, title, insight}
    """
    client = anthropic.Anthropic(api_key=api_key)

    system = (
        "You are an expert data scientist and visualization specialist. "
        "Analyze the provided dataset profile and return structured JSON. "
        "Recommend diverse, meaningful chart types that reveal patterns, distributions, "
        "correlations, and trends in the data. Be specific with column names."
    )

    prompt = f"""Analyze this dataset profile and return a JSON object with the following structure:

{{
  "dataset_summary": "2-3 sentence plain-English description of what this dataset contains",
  "key_insights": ["insight 1", "insight 2", ...],  // 5-7 short bullets
  "chart_recommendations": [
    {{
      "chart_type": "histogram|bar|scatter|box|violin|heatmap|pie|line|bubble|scatter_3d|treemap|funnel",
      "title": "Chart title",
      "x": "column_name or null",
      "y": "column_name or null",
      "color": "column_name or null",
      "size": "column_name or null",
      "z": "column_name or null (for 3D only)",
      "agg": "sum|mean|count|null",
      "insight": "1-2 sentence explanation of what this chart reveals"
    }},
    ...
  ]
}}

Important rules:
- Recommend 8-12 charts covering different types for variety
- Use only actual column names from the profile
- For heatmap, set chart_type="heatmap" and x=null, y=null (correlation matrix)
- For scatter_3d you need x, y, z columns
- For bubble chart, size must be a numeric column
- For treemap/funnel, x=categorical, y=numeric aggregation column
- Prioritize charts that reveal the most interesting patterns

Dataset Profile:
{json.dumps(profile, indent=2, default=str)}
"""

    response = client.messages.create(
        model=MODEL,
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    return json.loads(raw)


def generate_chart_narrative(chart_title: str, chart_type: str, insight: str, api_key: str) -> str:
    """Generate a concise 2-3 sentence narrative for a specific chart."""
    client = anthropic.Anthropic(api_key=api_key)
    prompt = (
        f"Write a 2-3 sentence analyst-style narrative for a {chart_type} chart titled '{chart_title}'. "
        f"Context: {insight}. Be specific, insightful, and actionable. No bullet points."
    )
    response = client.messages.create(
        model=MODEL,
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()
