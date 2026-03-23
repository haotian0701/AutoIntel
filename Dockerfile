FROM python:3.11-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml .
COPY src/ src/
COPY mcp_servers/ mcp_servers/

RUN uv pip install --system -e "."

EXPOSE 8000

CMD ["uvicorn", "crossmarket_intel.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
