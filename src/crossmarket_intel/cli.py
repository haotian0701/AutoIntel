"""CLI entry point for CrossMarket Intelligence Agent."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime

import structlog

structlog.configure(
    processors=[
        structlog.stdlib.add_log_level,
        structlog.dev.ConsoleRenderer(colors=True),
    ]
)

logger = structlog.get_logger()


def main():
    parser = argparse.ArgumentParser(
        description="CrossMarket Intelligence Agent — Trilingual market analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  crossmarket "比亚迪在欧洲市场的定价策略分析"
  crossmarket "BYD European pricing strategy" --lang en
  crossmarket "Vergleich der Batteriezellfertigung China vs Deutschland" --lang de
  crossmarket "固态电池中德专利布局对比" --output pdf
        """,
    )
    parser.add_argument("query", help="Research query (any language)")
    parser.add_argument(
        "--lang",
        choices=["en", "de", "zh"],
        default="en",
        help="Output report language (default: en)",
    )
    parser.add_argument(
        "--output",
        choices=["markdown", "json", "pdf"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--human-review",
        action="store_true",
        help="Enable human-in-the-loop plan review",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show detailed agent progress",
    )

    args = parser.parse_args()

    # Late import to avoid slow startup for --help
    from crossmarket_intel.graph.workflow import compile_graph

    logger.info("starting_analysis", query=args.query, output_lang=args.lang)

    # Compile graph
    compiled = compile_graph(enable_human_review=args.human_review)

    # Run
    trace_id = str(uuid.uuid4())[:8]
    initial_state = {
        "user_query": args.query,
        "output_language": args.lang,
        "trace_id": trace_id,
        "started_at": datetime.now().isoformat(),
    }

    try:
        if args.verbose:
            # Stream mode: show progress
            for event in compiled.stream(initial_state):
                for node_name, node_output in event.items():
                    step = node_output.get("current_step", "")
                    logger.info("step_complete", node=node_name, step=step)
            # Get final state
            result = compiled.invoke(initial_state)
        else:
            result = compiled.invoke(initial_state)

    except Exception as e:
        logger.error("pipeline_failed", error=str(e))
        sys.exit(1)

    # Output
    report = result.get("report")
    if report is None:
        logger.error("no_report_generated", errors=result.get("errors", []))
        sys.exit(1)

    if args.output == "json":
        print(json.dumps(report.model_dump(), ensure_ascii=False, indent=2, default=str))
    elif args.output == "markdown":
        _print_markdown(report)
    elif args.output == "pdf":
        _save_pdf(report, trace_id)

    logger.info("analysis_complete", trace_id=trace_id, sections=len(report.sections))


def _print_markdown(report):
    """Print report as formatted Markdown to stdout."""
    print(f"# {report.title}\n")
    print(f"*Generated: {report.generated_at}*\n")
    print(f"*Regions: {', '.join(report.regions_covered)} | Sources: {report.total_sources}*\n")
    print(f"## Executive Summary\n\n{report.executive_summary}\n")

    for section in report.sections:
        print(f"## {section.title}\n\n{section.content}\n")
        if section.sources:
            print("**Sources:**")
            for src in section.sources:
                print(f"- [{src.title}]({src.url}) ({src.language})")
            print()

    if report.entity_glossary:
        print("## Entity Glossary\n")
        print("| English | Chinese | German | Type |")
        print("|---------|---------|--------|------|")
        for entity in report.entity_glossary:
            zh = entity.names.get("zh", "—")
            de = entity.names.get("de", "—")
            print(f"| {entity.canonical_name} | {zh} | {de} | {entity.entity_type} |")
        print()

    if report.methodology_note:
        print(f"## Methodology\n\n{report.methodology_note}\n")


def _save_pdf(report, trace_id: str):
    """Save report as PDF. Placeholder — implement with reportlab or weasyprint."""
    filename = f"crossmarket_report_{trace_id}.md"
    with open(filename, "w", encoding="utf-8") as f:
        # Reuse markdown generation
        import io
        old_stdout = sys.stdout
        sys.stdout = buffer = io.StringIO()
        _print_markdown(report)
        sys.stdout = old_stdout
        f.write(buffer.getvalue())
    logger.info("report_saved", filename=filename, note="PDF generation not yet implemented — saved as Markdown")


if __name__ == "__main__":
    main()
