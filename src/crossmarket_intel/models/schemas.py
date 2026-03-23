"""Data models for the CrossMarket Intelligence pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Research planning
# ---------------------------------------------------------------------------


class ResearchSubTask(BaseModel):
    """A single research sub-task assigned to a language-specific researcher."""

    id: str = Field(description="Unique task identifier, e.g. 'cn_pricing_01'")
    region: str = Field(description="Target region: cn | de | en")
    query: str = Field(description="Search query in the target language")
    query_en: str = Field(description="English translation for logging/display")
    focus: str = Field(description="What specific info to extract")
    priority: int = Field(default=1, ge=1, le=3, description="1=high, 3=low")


class ResearchPlan(BaseModel):
    """Orchestrator's decomposed research plan."""

    original_query: str
    detected_language: str = Field(description="Language of user's input: zh | de | en")
    analysis_type: str = Field(description="e.g. competitive_analysis, policy_impact, market_entry")
    sub_tasks: list[ResearchSubTask]
    regions_involved: list[str] = Field(description="Which regions are needed")
    reasoning: str = Field(description="Why this decomposition was chosen")


# ---------------------------------------------------------------------------
# Research findings
# ---------------------------------------------------------------------------


class SourceInfo(BaseModel):
    """Metadata for a single source."""

    url: str = ""
    title: str = ""
    language: str = Field(description="zh | de | en")
    source_type: str = Field(default="web", description="web | patent | government | academic")
    published_date: str = ""
    credibility_score: float = Field(default=0.5, ge=0.0, le=1.0)


class Finding(BaseModel):
    """A single research finding with source attribution."""

    content: str = Field(description="The finding, always in English for internal processing")
    content_original: str = Field(default="", description="Original language content if non-English")
    source: SourceInfo
    relevance_score: float = Field(default=0.5, ge=0.0, le=1.0)
    task_id: str = Field(description="Which sub-task produced this finding")


class RegionFindings(BaseModel):
    """All findings from a single region's researcher."""

    region: str
    findings: list[Finding] = Field(default_factory=list)
    search_queries_used: list[str] = Field(default_factory=list)
    total_sources_scanned: int = 0
    research_duration_seconds: float = 0.0


# ---------------------------------------------------------------------------
# Synthesis
# ---------------------------------------------------------------------------


class EntityMapping(BaseModel):
    """Cross-lingual entity alignment entry."""

    canonical_name: str = Field(description="Canonical English name")
    names: dict[str, str] = Field(
        default_factory=dict, description="Language-specific names: {'zh': '宁德时代', 'de': 'CATL'}"
    )
    entity_type: str = Field(description="company | product | technology | regulation | person")


class ConflictRecord(BaseModel):
    """A detected conflict between sources."""

    topic: str
    claims: list[str] = Field(description="Conflicting claims from different sources")
    source_regions: list[str]
    severity: str = Field(description="low | medium | high")
    resolution: str = Field(default="", description="How the conflict was resolved")


class SynthesisResult(BaseModel):
    """Output of the cross-lingual synthesizer."""

    merged_findings: list[Finding] = Field(default_factory=list)
    entity_mappings: list[EntityMapping] = Field(default_factory=list)
    conflicts: list[ConflictRecord] = Field(default_factory=list)
    cross_region_insights: list[str] = Field(
        default_factory=list,
        description="Insights that only emerge from cross-region comparison",
    )
    conflict_ratio: float = Field(
        default=0.0, description="Fraction of findings with cross-source conflicts"
    )


# ---------------------------------------------------------------------------
# Review
# ---------------------------------------------------------------------------


class ReviewVerdict(str, Enum):
    PASS = "pass"
    NEEDS_RERESEARCH = "needs_reresearch"
    NEEDS_REVISION = "needs_revision"


class ReviewResult(BaseModel):
    """Fact-check reviewer output."""

    verdict: ReviewVerdict
    confidence: float = Field(ge=0.0, le=1.0)
    issues: list[str] = Field(default_factory=list)
    reresearch_queries: list[ResearchSubTask] = Field(
        default_factory=list, description="New tasks if verdict is needs_reresearch"
    )
    resolved_conflicts: list[ConflictRecord] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------


class ReportSection(BaseModel):
    """A section in the final report."""

    title: str
    content: str
    sources: list[SourceInfo] = Field(default_factory=list)
    charts: list[str] = Field(
        default_factory=list, description="Chart specification strings for rendering"
    )


class FinalReport(BaseModel):
    """The complete analysis report."""

    title: str
    executive_summary: str
    sections: list[ReportSection]
    entity_glossary: list[EntityMapping] = Field(default_factory=list)
    methodology_note: str = ""
    generated_at: datetime = Field(default_factory=datetime.now)
    output_language: str = Field(default="en", description="Report output language")
    total_sources: int = 0
    regions_covered: list[str] = Field(default_factory=list)
