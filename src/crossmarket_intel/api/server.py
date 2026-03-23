"""FastAPI server with WebSocket streaming for real-time research progress."""

from __future__ import annotations

import json
import uuid
from datetime import datetime

import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

logger = structlog.get_logger()

app = FastAPI(
    title="CrossMarket Intelligence API",
    description="Trilingual market intelligence agent — CN/DE/EN",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------


class AnalysisRequest(BaseModel):
    query: str
    output_language: str = "en"
    enable_human_review: bool = False


class AnalysisResponse(BaseModel):
    trace_id: str
    status: str
    report: dict | None = None
    errors: list[str] = []


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze(request: AnalysisRequest):
    """Run a full analysis synchronously and return the report."""
    from crossmarket_intel.graph.workflow import compile_graph

    trace_id = str(uuid.uuid4())[:8]
    compiled = compile_graph(enable_human_review=request.enable_human_review)

    try:
        result = compiled.invoke({
            "user_query": request.query,
            "output_language": request.output_language,
            "trace_id": trace_id,
            "started_at": datetime.now().isoformat(),
        })

        report = result.get("report")
        return AnalysisResponse(
            trace_id=trace_id,
            status="complete" if report else "failed",
            report=report.model_dump() if report else None,
            errors=result.get("errors", []),
        )
    except Exception as e:
        logger.error("analysis_failed", trace_id=trace_id, error=str(e))
        return AnalysisResponse(
            trace_id=trace_id,
            status="error",
            errors=[str(e)],
        )


# ---------------------------------------------------------------------------
# WebSocket endpoint for streaming progress
# ---------------------------------------------------------------------------


@app.websocket("/ws/analyze")
async def ws_analyze(websocket: WebSocket):
    """Stream analysis progress over WebSocket.

    Client sends: {"query": "...", "output_language": "en"}
    Server streams: {"type": "progress|result|error", "data": {...}}
    """
    await websocket.accept()

    try:
        # Receive query
        data = await websocket.receive_json()
        query = data.get("query", "")
        output_language = data.get("output_language", "en")

        if not query:
            await websocket.send_json({"type": "error", "data": {"message": "Empty query"}})
            return

        from crossmarket_intel.graph.workflow import compile_graph

        trace_id = str(uuid.uuid4())[:8]
        compiled = compile_graph()

        initial_state = {
            "user_query": query,
            "output_language": output_language,
            "trace_id": trace_id,
            "started_at": datetime.now().isoformat(),
        }

        # Stream events
        async for event in compiled.astream(initial_state):
            for node_name, node_output in event.items():
                step = node_output.get("current_step", node_name)

                await websocket.send_json({
                    "type": "progress",
                    "data": {
                        "node": node_name,
                        "step": step,
                        "trace_id": trace_id,
                    },
                })

        # Send final result
        result = await compiled.ainvoke(initial_state)
        report = result.get("report")

        await websocket.send_json({
            "type": "result",
            "data": {
                "trace_id": trace_id,
                "report": report.model_dump() if report else None,
                "errors": result.get("errors", []),
            },
        })

    except WebSocketDisconnect:
        logger.info("ws_disconnected")
    except Exception as e:
        logger.error("ws_error", error=str(e))
        try:
            await websocket.send_json({"type": "error", "data": {"message": str(e)}})
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Simple web UI (for demo purposes)
# ---------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
async def index():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>CrossMarket Intelligence</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-gray-50 min-h-screen">
        <div class="max-w-4xl mx-auto p-8">
            <h1 class="text-3xl font-bold text-gray-900 mb-2">
                CrossMarket Intelligence Agent
            </h1>
            <p class="text-gray-600 mb-8">
                Trilingual market analysis — CN · DE · EN
            </p>

            <div class="bg-white rounded-lg shadow p-6 mb-6">
                <textarea id="query" rows="3"
                    class="w-full border border-gray-300 rounded-lg p-3 text-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    placeholder="Enter your query in any language...&#10;例：比亚迪在欧洲市场的定价策略分析&#10;z.B.: Vergleich der Batteriezellfertigung China vs Deutschland"
                ></textarea>

                <div class="flex items-center gap-4 mt-4">
                    <select id="lang" class="border border-gray-300 rounded-lg px-3 py-2">
                        <option value="en">English report</option>
                        <option value="de">Deutscher Bericht</option>
                        <option value="zh">中文报告</option>
                    </select>
                    <button onclick="runAnalysis()"
                        class="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700 transition font-medium">
                        Analyze
                    </button>
                </div>
            </div>

            <div id="progress" class="space-y-2 mb-6"></div>
            <div id="report" class="bg-white rounded-lg shadow p-6 hidden"></div>
        </div>

        <script>
        function runAnalysis() {
            const query = document.getElementById('query').value;
            const lang = document.getElementById('lang').value;
            const progress = document.getElementById('progress');
            const report = document.getElementById('report');

            progress.innerHTML = '';
            report.classList.add('hidden');

            const ws = new WebSocket(`ws://${location.host}/ws/analyze`);

            ws.onopen = () => {
                ws.send(JSON.stringify({ query, output_language: lang }));
                addProgress('🚀 Starting analysis...', 'blue');
            };

            ws.onmessage = (event) => {
                const msg = JSON.parse(event.data);

                if (msg.type === 'progress') {
                    const labels = {
                        orchestrator: '📋 Planning research...',
                        researcher_cn: '🇨🇳 Searching Chinese sources...',
                        researcher_de: '🇩🇪 Searching German sources...',
                        researcher_en: '🌍 Searching English sources...',
                        synthesizer: '🔗 Cross-lingual synthesis...',
                        reviewer: '✅ Fact-checking...',
                        writer: '📝 Writing report...',
                    };
                    addProgress(labels[msg.data.node] || msg.data.step, 'gray');
                }

                if (msg.type === 'result') {
                    addProgress('✨ Complete!', 'green');
                    if (msg.data.report) {
                        renderReport(msg.data.report);
                    }
                }

                if (msg.type === 'error') {
                    addProgress('❌ ' + msg.data.message, 'red');
                }
            };
        }

        function addProgress(text, color) {
            const div = document.createElement('div');
            div.className = `text-${color}-600 text-sm font-medium`;
            div.textContent = text;
            document.getElementById('progress').appendChild(div);
        }

        function renderReport(r) {
            const el = document.getElementById('report');
            el.classList.remove('hidden');
            let html = `<h2 class="text-2xl font-bold mb-4">${r.title}</h2>`;
            html += `<p class="text-gray-500 text-sm mb-4">Regions: ${r.regions_covered.join(', ')} | Sources: ${r.total_sources}</p>`;
            html += `<div class="bg-blue-50 rounded-lg p-4 mb-6"><p class="text-blue-900">${r.executive_summary}</p></div>`;
            for (const s of r.sections) {
                html += `<h3 class="text-xl font-semibold mt-6 mb-2">${s.title}</h3>`;
                html += `<div class="text-gray-700 whitespace-pre-wrap">${s.content}</div>`;
            }
            el.innerHTML = html;
        }
        </script>
    </body>
    </html>
    """
