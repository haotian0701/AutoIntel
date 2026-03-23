"""Application configuration with multi-model routing."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class MarketRegion(str, Enum):
    """Supported market regions."""

    CN = "cn"
    DE = "de"
    EN = "en"


class AgentRole(str, Enum):
    """Agent roles for model routing."""

    ORCHESTRATOR = "orchestrator"
    RESEARCHER = "researcher"
    SYNTHESIZER = "synthesizer"
    REVIEWER = "reviewer"
    WRITER = "writer"


# Default model assignments — optimized for cost vs capability
_DEFAULT_MODELS: dict[AgentRole, str] = {
    AgentRole.ORCHESTRATOR: "deepseek/deepseek-r1:free",
    AgentRole.RESEARCHER: "deepseek/deepseek-r1:free",
    AgentRole.SYNTHESIZER: "deepseek/deepseek-r1:free",
    AgentRole.REVIEWER: "deepseek/deepseek-r1:free",
    AgentRole.WRITER: "deepseek/deepseek-r1:free",
}


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    # API keys
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    openai_api_key: str = field(
        default_factory=lambda: os.getenv("OPENROUTER_API_KEY", os.getenv("OPENAI_API_KEY", ""))
    )
    openai_base_url: str = field(
        default_factory=lambda: os.getenv(
            "OPENROUTER_BASE_URL",
            os.getenv("OPENAI_BASE_URL", os.getenv("OPENAI_API_BASE", "")),
        )
    )
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))

    # Model routing
    model_orchestrator: str = field(
        default_factory=lambda: os.getenv(
            "MODEL_ORCHESTRATOR", _DEFAULT_MODELS[AgentRole.ORCHESTRATOR]
        )
    )
    model_researcher: str = field(
        default_factory=lambda: os.getenv(
            "MODEL_RESEARCHER", _DEFAULT_MODELS[AgentRole.RESEARCHER]
        )
    )
    model_synthesizer: str = field(
        default_factory=lambda: os.getenv(
            "MODEL_SYNTHESIZER", _DEFAULT_MODELS[AgentRole.SYNTHESIZER]
        )
    )
    model_reviewer: str = field(
        default_factory=lambda: os.getenv("MODEL_REVIEWER", _DEFAULT_MODELS[AgentRole.REVIEWER])
    )
    model_writer: str = field(
        default_factory=lambda: os.getenv("MODEL_WRITER", _DEFAULT_MODELS[AgentRole.WRITER])
    )

    # Research settings
    max_search_results_per_query: int = 8
    max_research_iterations: int = 3
    conflict_threshold: float = 0.3  # triggers re-research if > 30% sources conflict

    # Server
    host: str = field(default_factory=lambda: os.getenv("HOST", "0.0.0.0"))
    port: int = field(default_factory=lambda: int(os.getenv("PORT", "8000")))

    # Paths
    prompts_dir: Path = Path(__file__).parent / "prompts"
    output_dir: Path = Path("outputs")

    def get_model(self, role: AgentRole) -> str:
        """Get the configured model for a given agent role."""
        mapping = {
            AgentRole.ORCHESTRATOR: self.model_orchestrator,
            AgentRole.RESEARCHER: self.model_researcher,
            AgentRole.SYNTHESIZER: self.model_synthesizer,
            AgentRole.REVIEWER: self.model_reviewer,
            AgentRole.WRITER: self.model_writer,
        }
        return mapping[role]


# Singleton
settings = Settings()
