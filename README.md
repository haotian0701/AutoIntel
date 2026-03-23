# CrossMarket Intelligence Agent

A trilingual (CN/DE/EN) multi-agent system for cross-border market analysis,
built with LangGraph. Specializes in automotive industry intelligence across
Chinese, German, and global markets.

## Architecture

```
User Query (any language)
        │
        ▼
┌─────────────────────┐
│  Orchestrator Agent  │  ← Plans research, decomposes into sub-tasks
└────┬───────┬────────┘
     │       │       │
     ▼       ▼       ▼
┌────────┐┌────────┐┌────────┐
│CN Agent││DE Agent││EN Agent│  ← Language-specific researchers (parallel)
└────┬───┘└───┬────┘└───┬────┘
     │        │         │
     ▼        ▼         ▼
  36kr     Handelsblatt  Reuters
  Gasgoo   VDA/KBA       Bloomberg
  CNIPA    DPMA          USPTO/EPO
  MIIT     EU regs       OICA
     │        │         │
     └────────┼─────────┘
              ▼
┌─────────────────────────┐
│ Cross-Lingual Synthesizer│  ← Entity alignment, dedup, conflict detection
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│   Fact-Check Reviewer    │  ← Cross-source validation
└────────────┬────────────┘
             ▼
┌─────────────────────────┐
│     Report Writer        │  ← Structured output with charts + citations
└────────────┬────────────┘
             ▼
    PDF / Markdown / Web
```

## Quick Start

```bash
# 1. Clone and install
git clone https://github.com/YOUR_USERNAME/crossmarket-intel.git
cd crossmarket-intel
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# 2. Configure
cp .env.example .env
# Edit .env with your API keys

# 3. Run CLI
python -m crossmarket_intel.cli "比亚迪在欧洲市场的定价策略分析"

# 4. Run web UI
uvicorn crossmarket_intel.api.server:app --reload
# Visit http://localhost:8000
```

## Project Structure

```
crossmarket-intel/
├── src/crossmarket_intel/
│   ├── agents/           # LangGraph agent definitions
│   │   ├── orchestrator.py
│   │   ├── researcher.py
│   │   ├── synthesizer.py
│   │   ├── reviewer.py
│   │   └── writer.py
│   ├── graph/            # LangGraph workflow
│   │   ├── state.py      # Shared state schema
│   │   └── workflow.py   # Graph construction
│   ├── tools/            # MCP-compatible tool definitions
│   │   ├── cn/           # Chinese market tools
│   │   ├── de/           # German market tools
│   │   └── global_/      # Global/English tools
│   ├── models/           # Pydantic data models
│   ├── prompts/          # Prompt templates (per agent)
│   ├── api/              # FastAPI server
│   └── cli.py            # CLI entry point
├── mcp_servers/          # Standalone MCP servers
│   ├── cn_market/
│   ├── de_market/
│   └── global_market/
├── tests/
├── configs/
├── pyproject.toml
└── .env.example
```

## Key Features

- **Trilingual research**: Native Chinese, German, English source processing
- **Parallel execution**: Language-specific researchers run concurrently
- **Cross-lingual entity alignment**: "宁德时代" = "CATL" = "Contemporary Amperex"
- **Fact-check loop**: Reviewer can trigger re-research on conflicts
- **Human-in-the-loop**: Optional plan review before execution
- **Multi-model routing**: Cost-optimized model selection per task
- **MCP-compatible tools**: Extensible data source architecture
- **Professional output**: PDF/Markdown reports with charts and citations

## Tech Stack

- **Agent framework**: LangGraph
- **LLMs**: Claude Sonnet (orchestration/synthesis), Claude Haiku (summarization)
- **Search**: Tavily API + domain-specific scrapers
- **Data**: MCP server architecture per market region
- **API**: FastAPI + WebSocket (streaming progress)
- **Frontend**: NextJS + Tailwind (separate repo, planned)
- **Reports**: Jinja2 templates + matplotlib + python-docx

## License

MIT
