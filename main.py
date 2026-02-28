#!/usr/bin/env python3
"""
AI Visual Analytics — CLI entry point
Usage: python main.py --file data.csv [--output ./output]
"""

from __future__ import annotations
import argparse
import os
import sys
import webbrowser
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.text import Text
from rich import box

from src.data_loader import load_dataset, preprocess, profile as compute_profile
from src.ai_analyzer import analyze_dataset
from src.chart_generator import build_chart, make_overview_dashboard
from src.dashboard import build_dashboard

load_dotenv()
console = Console()


BANNER = r"""
  ╔═══════════════════════════════════════════════════════╗
  ║   █████╗ ██╗    ██╗   ██╗██╗███████╗██╗   ██╗ █████╗ ║
  ║  ██╔══██╗██║    ██║   ██║██║██╔════╝██║   ██║██╔══██╗║
  ║  ███████║██║    ██║   ██║██║███████╗██║   ██║███████║║
  ║  ██╔══██║██║    ╚██╗ ██╔╝██║╚════██║██║   ██║██╔══██║║
  ║  ██║  ██║██║     ╚████╔╝ ██║███████║╚██████╔╝██║  ██║║
  ║  ╚═╝  ╚═╝╚═╝      ╚═══╝  ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝║
  ║         AI-Powered Dataset Visualization Suite        ║
  ╚═══════════════════════════════════════════════════════╝
"""


def print_banner():
    console.print(Text(BANNER, style="bold cyan"))


def print_profile_table(prof: dict):
    table = Table(title="Dataset Profile", box=box.ROUNDED, border_style="cyan",
                  show_header=True, header_style="bold magenta")
    table.add_column("Column", style="bold white", min_width=20)
    table.add_column("Type", style="cyan")
    table.add_column("Nulls", style="yellow")
    table.add_column("Unique", style="green")
    table.add_column("Summary", style="dim white")

    for col in prof["columns"]:
        summary = ""
        if "min" in col:
            summary = f"min={col['min']:.2g}  max={col['max']:.2g}  mean={col['mean']:.2g}"
        elif "top_values" in col:
            top = list(col["top_values"].items())[:3]
            summary = "  ".join(f"{k}({v})" for k, v in top)
        table.add_row(
            col["name"], col["dtype"],
            str(col["nulls"]), str(col["unique"]), summary
        )
    console.print(table)


def run(file_path: str, output_dir: str, open_browser: bool):
    print_banner()

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[bold red]Error:[/] ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")
        sys.exit(1)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # ── Step 1: Load data ───────────────────────────────────────────────────
    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"), console=console) as prog:
        t = prog.add_task("Loading dataset...", total=None)
        df = load_dataset(file_path)
        df = preprocess(df)
        prof = compute_profile(df)
        prog.update(t, completed=True)

    console.print(Panel(
        f"[bold green]✓[/] Loaded [bold]{Path(file_path).name}[/]  "
        f"[cyan]{prof['rows']:,} rows × {prof['cols']} columns[/]",
        border_style="green"
    ))
    print_profile_table(prof)

    # ── Step 2: AI analysis ─────────────────────────────────────────────────
    console.print("\n[bold cyan]Sending dataset profile to Claude AI...[/]")
    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"), console=console) as prog:
        t = prog.add_task("Analyzing with Claude claude-sonnet-4-6...", total=None)
        analysis = analyze_dataset(prof, api_key)
        prog.update(t, completed=True)

    console.print(Panel(
        f"[bold yellow]Dataset Summary[/]\n{analysis.get('dataset_summary', '')}",
        border_style="yellow", padding=(1, 2)
    ))

    insights = analysis.get("key_insights", [])
    if insights:
        ins_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
        ins_table.add_column("", style="bold yellow")
        ins_table.add_column("", style="white")
        for i, ins in enumerate(insights, 1):
            ins_table.add_row(f"[{i}]", ins)
        console.print(ins_table)

    recs = analysis.get("chart_recommendations", [])
    console.print(f"\n[bold green]Claude recommended {len(recs)} charts[/]")

    # ── Step 3: Overview dashboard ──────────────────────────────────────────
    console.print("\n[bold cyan]Building overview dashboard...[/]")
    overview_fig = make_overview_dashboard(df)

    # ── Step 4: Build charts ────────────────────────────────────────────────
    charts = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[cyan]{task.description}"),
        BarColumn(bar_width=30),
        TaskProgressColumn(),
        console=console,
    ) as prog:
        t = prog.add_task("Generating charts", total=len(recs))
        for rec in recs:
            prog.update(t, description=f"[cyan]{rec.get('chart_type','chart').ljust(12)} → {rec.get('title','')[:40]}")
            fig = build_chart(df, rec)
            if fig is not None:
                charts.append({
                    "title": rec.get("title", ""),
                    "insight": rec.get("insight", ""),
                    "fig": fig,
                    "wide": rec.get("chart_type") in ("heatmap", "scatter_3d", "treemap"),
                })
                console.print(f"  [green]✓[/] {rec.get('chart_type','').ljust(12)} — {rec.get('title','')}")
            else:
                console.print(f"  [yellow]✗[/] {rec.get('chart_type','').ljust(12)} — {rec.get('title','')} [dim](skipped)[/dim]")
            prog.advance(t)

    console.print(f"\n[bold green]{len(charts)} charts generated successfully[/]")

    # ── Step 5: Render dashboard ────────────────────────────────────────────
    stem = Path(file_path).stem
    out_html = str(output_path / f"{stem}_dashboard.html")

    with Progress(SpinnerColumn(), TextColumn("[cyan]{task.description}"), console=console) as prog:
        t = prog.add_task("Rendering HTML dashboard...", total=None)
        build_dashboard(
            dataset_name=file_path,
            analysis=analysis,
            charts=charts,
            overview_fig=overview_fig,
            profile=prof,
            output_path=out_html,
        )
        prog.update(t, completed=True)

    console.print(Panel(
        f"[bold green]✓ Dashboard ready![/]\n\n"
        f"[white]File:[/]   [cyan]{out_html}[/]\n"
        f"[white]Charts:[/] [cyan]{len(charts)}[/]\n\n"
        f"[dim]Open in browser:[/] [cyan]open {out_html}[/]",
        title="[bold green]Success",
        border_style="green",
        padding=(1, 2),
    ))

    if open_browser:
        webbrowser.open(f"file://{Path(out_html).resolve()}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Visual Analytics — auto-generate beautiful dashboards from any dataset",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n  python main.py --file data.csv\n  python main.py --file sales.csv --output ./reports",
    )
    parser.add_argument("--file", required=True, help="Path to CSV / Excel / JSON dataset")
    parser.add_argument("--output", default="./output", help="Output directory (default: ./output)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the dashboard")
    args = parser.parse_args()
    run(args.file, args.output, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
