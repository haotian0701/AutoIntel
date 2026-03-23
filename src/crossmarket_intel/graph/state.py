"""LangGraph shared state for the CrossMarket Intelligence pipeline.

The state flows through: orchestrator → researchers (parallel) → synthesizer → reviewer → writer.
Reviewer can loop back to researchers if conflicts exceed threshold.
"""

from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Annotated, Any

from langgraph.graph import MessagesState

from crossmarket_intel.models.schemas import (
    FinalReport,
    RegionFindings,
    ResearchPlan,
    ReviewResult,
    SynthesisResult,
)


def _merge_region_findings(
    existing: dict[str, RegionFindings], new: dict[str, RegionFindings]
) -> dict[str, RegionFindings]:
    """Merge region findings — new findings extend existing ones per region."""
    merged = {**existing}
    for region, findings in new.items():
        if region in merged:
            merged[region] = RegionFindings(
                region=region,
                findings=merged[region].findings + findings.findings,
                search_queries_used=(
                    merged[region].search_queries_used + findings.search_queries_used
                ),
                total_sources_scanned=(
                    merged[region].total_sources_scanned + findings.total_sources_scanned
                ),
                research_duration_seconds=(
                    merged[region].research_duration_seconds + findings.research_duration_seconds
                ),
            )
        else:
            merged[region] = findings
    return merged


@dataclass
class CrossMarketState:
    """Shared state across all agents in the LangGraph pipeline.

    Uses reducers for fields that get incrementally updated by multiple nodes.
    """

    # --- Input ---
    user_query: str = ""
    output_language: str = "en"  # desired report language

    # --- Orchestrator output ---
    research_plan: ResearchPlan | None = None

    # --- Researcher outputs (merged across iterations) ---
    region_findings: Annotated[dict[str, RegionFindings], _merge_region_findings] = field(
        default_factory=dict
    )

    # --- Synthesizer output ---
    synthesis: SynthesisResult | None = None

    # --- Reviewer output ---
    review: ReviewResult | None = None
    review_iteration: int = 0

    # --- Writer output ---
    report: FinalReport | None = None

    # --- Control flow ---
    current_step: str = "start"
    errors: Annotated[list[str], operator.add] = field(default_factory=list)

    # --- Metadata ---
    trace_id: str = ""
    started_at: str = ""
