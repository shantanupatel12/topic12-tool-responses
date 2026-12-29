"""HTTP API for the Topic 12 tool-response demonstration."""
from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from topic12 import ToolObserver, run_ablation, search_orders

app = FastAPI(
    title="Topic 12 — Tool Response Processor",
    description="Demonstrates structured tool responses, token budgeting, retries, caching and ablation.",
    version="1.0.0",
)

observer = ToolObserver(budget=120, max_steps=50, timeout=2)

class ToolRequest(BaseModel):
    status: str | None = Field(default=None, description="Optional order status: shipped or processing")

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": "topic12-tool-responses"}

@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "Topic 12 Tool Response Processor API",
        "docs": "/docs",
        "health": "/health",
        "ablation": "/ablation",
    }

@app.post("/run")
def run_tool(request: ToolRequest) -> dict[str, Any]:
    if request.status not in (None, "shipped", "processing"):
        raise HTTPException(status_code=422, detail="status must be 'shipped', 'processing', or null")
    return observer.observe(
        "search_orders",
        {"status": request.status},
        search_orders,
    )

@app.get("/ablation")
def ablation() -> dict[str, Any]:
    return run_ablation()

@app.get("/logs")
def logs() -> dict[str, Any]:
    return {"events": observer.logs, "event_count": len(observer.logs)}
