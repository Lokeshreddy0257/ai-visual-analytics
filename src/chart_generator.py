"""Plotly chart generation engine."""

from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
from plotly.subplots import make_subplots
from rich.console import Console

warnings.filterwarnings("ignore")
console = Console()

# Unified color palette
PALETTE = px.colors.qualitative.Vivid
SEQUENTIAL = "Viridis"
DIVERGING = "RdBu"

PLOTLY_TEMPLATE = "plotly_dark"


def _apply_style(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=18, color="#FFFFFF"), x=0.5),
        template=PLOTLY_TEMPLATE,
        paper_bgcolor="#1a1a2e",
        plot_bgcolor="#16213e",
        font=dict(color="#e0e0e0"),
        margin=dict(t=60, b=40, l=40, r=40),
        legend=dict(bgcolor="rgba(0,0,0,0.4)", bordercolor="#444"),
    )
    return fig


def make_histogram(df: pd.DataFrame, x: str, color: str | None, title: str) -> go.Figure:
    fig = px.histogram(
        df, x=x, color=color, nbins=40,
        marginal="box", opacity=0.85,
        color_discrete_sequence=PALETTE,
        barmode="overlay",
    )
    return _apply_style(fig, title)


def make_bar(df: pd.DataFrame, x: str, y: str, color: str | None,
             agg: str | None, title: str) -> go.Figure:
    agg = agg or "sum"
    if agg == "count":
        plot_df = df[x].value_counts().reset_index()
        plot_df.columns = [x, "count"]
        y = "count"
    else:
        fn = {"sum": "sum", "mean": "mean"}.get(agg, "sum")
        plot_df = df.groupby(x, observed=True)[y].agg(fn).reset_index()

    plot_df = plot_df.nlargest(20, y) if len(plot_df) > 20 else plot_df

    fig = px.bar(
        plot_df, x=x, y=y, color=color if color and color in plot_df.columns else x,
        color_discrete_sequence=PALETTE, text_auto=".2s",
    )
    fig.update_traces(textposition="outside")
    return _apply_style(fig, title)


def make_scatter(df: pd.DataFrame, x: str, y: str, color: str | None,
                 size: str | None, title: str) -> go.Figure:
    sample = df.sample(min(2000, len(df)), random_state=42) if len(df) > 2000 else df
    fig = px.scatter(
        sample, x=x, y=y, color=color, size=size,
        trendline="ols" if color is None else None,
        color_discrete_sequence=PALETTE,
        opacity=0.75,
        hover_data=sample.columns[:5].tolist(),
    )
    return _apply_style(fig, title)


def make_box(df: pd.DataFrame, x: str | None, y: str, color: str | None,
             title: str) -> go.Figure:
    fig = px.box(
        df, x=x, y=y, color=color or x,
        color_discrete_sequence=PALETTE,
        points="outliers",
        notched=True,
    )
    return _apply_style(fig, title)


def make_violin(df: pd.DataFrame, x: str | None, y: str, color: str | None,
                title: str) -> go.Figure:
    fig = px.violin(
        df, x=x, y=y, color=color or x,
        color_discrete_sequence=PALETTE,
        box=True, points="suspectedoutliers",
    )
    return _apply_style(fig, title)


def make_heatmap(df: pd.DataFrame, title: str) -> go.Figure:
    numeric = df.select_dtypes(include=np.number)
    if len(numeric.columns) < 2:
        return None
    corr = numeric.corr().round(2)
    fig = px.imshow(
        corr,
        color_continuous_scale=DIVERGING,
        zmin=-1, zmax=1,
        text_auto=True,
        aspect="auto",
    )
    fig.update_traces(textfont_size=11)
    return _apply_style(fig, title)


def make_pie(df: pd.DataFrame, x: str, y: str | None, agg: str | None,
             title: str) -> go.Figure:
    agg = agg or "count"
    if agg == "count" or y is None:
        plot_df = df[x].value_counts().reset_index()
        plot_df.columns = [x, "count"]
        val_col = "count"
    else:
        fn = {"sum": "sum", "mean": "mean"}.get(agg, "sum")
        plot_df = df.groupby(x, observed=True)[y].agg(fn).reset_index()
        val_col = y

    plot_df = plot_df.nlargest(12, val_col)

    fig = px.pie(
        plot_df, names=x, values=val_col,
        color_discrete_sequence=PALETTE,
        hole=0.4,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _apply_style(fig, title)


def make_line(df: pd.DataFrame, x: str, y: str, color: str | None,
              title: str) -> go.Figure:
    plot_df = df.sort_values(x)
    fig = px.line(
        plot_df, x=x, y=y, color=color,
        color_discrete_sequence=PALETTE,
        markers=True,
    )
    fig.update_traces(line=dict(width=2))
    return _apply_style(fig, title)


def make_bubble(df: pd.DataFrame, x: str, y: str, size: str,
                color: str | None, title: str) -> go.Figure:
    sample = df.sample(min(500, len(df)), random_state=42) if len(df) > 500 else df
    fig = px.scatter(
        sample, x=x, y=y, size=size, color=color,
        color_discrete_sequence=PALETTE,
        size_max=60, opacity=0.8,
    )
    return _apply_style(fig, title)


def make_scatter_3d(df: pd.DataFrame, x: str, y: str, z: str,
                    color: str | None, title: str) -> go.Figure:
    sample = df.sample(min(1000, len(df)), random_state=42) if len(df) > 1000 else df
    fig = px.scatter_3d(
        sample, x=x, y=y, z=z, color=color,
        color_discrete_sequence=PALETTE,
        opacity=0.8,
    )
    fig.update_traces(marker=dict(size=4))
    return _apply_style(fig, title)


def make_treemap(df: pd.DataFrame, x: str, y: str, agg: str | None,
                 title: str) -> go.Figure:
    agg = agg or "sum"
    fn = {"sum": "sum", "mean": "mean", "count": "count"}.get(agg, "sum")
    plot_df = df.groupby(x, observed=True)[y].agg(fn).reset_index()
    fig = px.treemap(
        plot_df, path=[x], values=y,
        color=y, color_continuous_scale=SEQUENTIAL,
    )
    return _apply_style(fig, title)


def make_funnel(df: pd.DataFrame, x: str, y: str, agg: str | None,
                title: str) -> go.Figure:
    agg = agg or "sum"
    fn = {"sum": "sum", "mean": "mean", "count": "count"}.get(agg, "sum")
    plot_df = df.groupby(x, observed=True)[y].agg(fn).reset_index()
    plot_df = plot_df.sort_values(y, ascending=False).head(10)
    fig = px.funnel(plot_df, x=y, y=x, color=x,
                    color_discrete_sequence=PALETTE)
    return _apply_style(fig, title)


# ── Overview dashboard ──────────────────────────────────────────────────────

def make_overview_dashboard(df: pd.DataFrame) -> go.Figure:
    """A multi-panel quick-look dashboard: histograms + correlation heatmap."""
    numeric = df.select_dtypes(include=np.number).columns.tolist()[:6]
    n = len(numeric)
    if n == 0:
        return None

    cols = min(3, n)
    rows = (n + cols - 1) // cols + 1          # extra row for heatmap

    fig = make_subplots(
        rows=rows, cols=cols,
        subplot_titles=[f"Distribution: {c}" for c in numeric] + ["Correlation Heatmap"],
        vertical_spacing=0.12,
        horizontal_spacing=0.08,
    )

    for i, col in enumerate(numeric):
        r, c = divmod(i, cols)
        data = df[col].dropna()
        fig.add_trace(
            go.Histogram(x=data, name=col, marker_color=PALETTE[i % len(PALETTE)],
                         showlegend=False, opacity=0.8),
            row=r + 1, col=c + 1,
        )

    # Correlation heatmap in last row spanning all cols
    if n >= 2:
        corr = df[numeric].corr().values
        labels = numeric
        heatmap = go.Heatmap(
            z=corr, x=labels, y=labels,
            colorscale=DIVERGING, zmin=-1, zmax=1,
            text=[[f"{v:.2f}" for v in row] for row in corr],
            texttemplate="%{text}",
            showscale=True,
        )
        fig.add_trace(heatmap, row=rows, col=1)
        fig.update_layout(**{f"xaxis{rows * cols - cols + 1}": dict(domain=[0, 1])})

    fig.update_layout(
        title=dict(text="Dataset Overview Dashboard", font=dict(size=22, color="#FFFFFF"), x=0.5),
        template=PLOTLY_TEMPLATE,
        paper_bgcolor="#1a1a2e",
        plot_bgcolor="#16213e",
        font=dict(color="#e0e0e0"),
        height=300 * rows,
        showlegend=False,
        margin=dict(t=80, b=40, l=40, r=40),
    )
    return fig


CHART_DISPATCH = {
    "histogram": make_histogram,
    "bar": make_bar,
    "scatter": make_scatter,
    "box": make_box,
    "violin": make_violin,
    "heatmap": make_heatmap,
    "pie": make_pie,
    "line": make_line,
    "bubble": make_bubble,
    "scatter_3d": make_scatter_3d,
    "treemap": make_treemap,
    "funnel": make_funnel,
}


def build_chart(df: pd.DataFrame, rec: dict) -> go.Figure | None:
    """Route a chart recommendation dict to the appropriate builder."""
    ctype = rec.get("chart_type", "").lower()
    title = rec.get("title", ctype.title())
    x = rec.get("x")
    y = rec.get("y")
    color = rec.get("color")
    size = rec.get("size")
    z = rec.get("z")
    agg = rec.get("agg")

    # Validate columns exist
    def col_ok(c):
        return c and c in df.columns

    try:
        if ctype == "histogram":
            if not col_ok(x):
                return None
            return make_histogram(df, x, color if col_ok(color) else None, title)

        elif ctype == "bar":
            if not col_ok(x):
                return None
            y = y if col_ok(y) else None
            return make_bar(df, x, y, color if col_ok(color) else None, agg, title)

        elif ctype == "scatter":
            if not (col_ok(x) and col_ok(y)):
                return None
            return make_scatter(df, x, y, color if col_ok(color) else None,
                                size if col_ok(size) else None, title)

        elif ctype == "box":
            if not col_ok(y):
                return None
            return make_box(df, x if col_ok(x) else None, y,
                            color if col_ok(color) else None, title)

        elif ctype == "violin":
            if not col_ok(y):
                return None
            return make_violin(df, x if col_ok(x) else None, y,
                               color if col_ok(color) else None, title)

        elif ctype == "heatmap":
            return make_heatmap(df, title)

        elif ctype == "pie":
            if not col_ok(x):
                return None
            return make_pie(df, x, y if col_ok(y) else None, agg, title)

        elif ctype == "line":
            if not (col_ok(x) and col_ok(y)):
                return None
            return make_line(df, x, y, color if col_ok(color) else None, title)

        elif ctype == "bubble":
            if not (col_ok(x) and col_ok(y) and col_ok(size)):
                return None
            return make_bubble(df, x, y, size, color if col_ok(color) else None, title)

        elif ctype == "scatter_3d":
            if not (col_ok(x) and col_ok(y) and col_ok(z)):
                return None
            return make_scatter_3d(df, x, y, z, color if col_ok(color) else None, title)

        elif ctype == "treemap":
            if not (col_ok(x) and col_ok(y)):
                return None
            return make_treemap(df, x, y, agg, title)

        elif ctype == "funnel":
            if not (col_ok(x) and col_ok(y)):
                return None
            return make_funnel(df, x, y, agg, title)

    except Exception as e:
        console.print(f"[yellow]  Warning: could not build {ctype} chart '{title}': {e}[/yellow]")
        return None

    return None
