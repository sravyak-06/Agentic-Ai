"""FastAPI service that exposes the Exercise 7 web-lookup agent."""

import logging
import re
import time
import urllib.error
import xml.etree.ElementTree as ET
from typing import Any

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from exp7_web_lookup_agent.web_lookup_agent import (
    load_env,
    news_run,
    uni_run,
    weather_run,
)


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("agent_api")

load_env()

app = FastAPI(
    title="Agentic AI Lab - Exercise 8",
    description="A web API for the Exercise 7 weather, news, and university lookup agent.",
    version="1.0.0",
)


class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=200,
        examples=["weather in Hyderabad"],
    )


class Evaluation(BaseModel):
    relevance_score: float
    accuracy_score: float | None
    accuracy_note: str
    latency_ms: float


class QueryResponse(BaseModel):
    success: bool
    intent: str
    answer: str
    data: Any | None
    evaluation: Evaluation


@app.middleware("http")
async def log_request_and_response(request: Request, call_next):
    started = time.perf_counter()
    logger.info("request method=%s path=%s", request.method, request.url.path)
    response = None
    try:
        response = await call_next(request)
        return response
    except Exception:
        logger.exception("request_failed method=%s path=%s", request.method, request.url.path)
        raise
    finally:
        status_code = response.status_code if response is not None else 500
        elapsed_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "response method=%s path=%s status=%s latency_ms=%.2f",
            request.method,
            request.url.path,
            status_code,
            elapsed_ms,
        )


def _response(
    *,
    success: bool,
    intent: str,
    answer: str,
    data: Any | None,
    started: float,
) -> dict[str, Any]:
    return {
        "success": success,
        "intent": intent,
        "answer": answer,
        "data": data,
        "evaluation": {
            "relevance_score": 1.0 if intent in {"weather", "news", "university"} else 0.0,
            "accuracy_score": None,
            "accuracy_note": "Not scored: no reference answer was provided.",
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        },
    }


def _extract_location(question: str) -> str | None:
    match = re.search(
        r"\b(?:in|for|at|of)\s+([a-z .,'-]+?)(?:\s+(?:today|now|tomorrow))?\s*[?.!]*$",
        question,
        re.IGNORECASE,
    )
    return match.group(1).strip() if match else None


def _route_question(question: str) -> tuple[str, Any, Any] | tuple[str, None, None]:
    normalized = question.lower()
    if re.search(r"\b(weather|temperature|forecast|rain|climate)\b", normalized):
        location = _extract_location(question)
        return "weather", location, weather_run
    if re.search(r"\b(news|headlines?|current affairs|breaking news|top stories)\b", normalized):
        return "news", question, news_run
    if re.search(r"\b(universit(y|ies)|college|colleges)\b", normalized):
        match = re.search(r"\b(?:in|of|from)\s+([a-z .'-]+?)\s*[?.!]*$", question, re.IGNORECASE)
        if match:
            return "university", {"country": match.group(1).title()}, uni_run
        match = re.search(r"\b(?:named|called|name)\s+([a-z .'-]+?)\s*[?.!]*$", question, re.IGNORECASE)
        if match:
            return "university", {"name": match.group(1).strip()}, uni_run
        return "university", None, None
    return "unsupported", None, None


def _run_agent_query(question: str) -> JSONResponse:
    started = time.perf_counter()
    question = question.strip()
    logger.info("agent_request question=%r", question)

    if not question:
        body = _response(
            success=False,
            intent="unsupported",
            answer="Please enter a non-empty question.",
            data=None,
            started=started,
        )
        return JSONResponse(status_code=422, content=body)

    intent, argument, run_tool = _route_question(question)
    logger.info("agent_route intent=%s", intent)

    if intent == "unsupported":
        body = _response(
            success=False,
            intent=intent,
            answer=(
                "I can answer weather, news, and university questions. Try "
                "'weather in Hyderabad', 'latest news about cricket', or "
                "'universities in India'."
            ),
            data=None,
            started=started,
        )
        logger.info("agent_response success=false intent=%s", intent)
        return JSONResponse(status_code=200, content=body)

    if argument is None or run_tool is None:
        examples = {
            "weather": "Please include a location, for example 'weather in Hyderabad'.",
            "university": "Please include a country or university name, for example 'universities in India'.",
        }
        body = _response(
            success=False,
            intent=intent,
            answer=examples[intent],
            data=None,
            started=started,
        )
        logger.info("agent_response success=false intent=%s", intent)
        return JSONResponse(status_code=200, content=body)

    try:
        _, structured, answer = run_tool(argument)
    except (
        ET.ParseError,
        KeyError,
        LookupError,
        PermissionError,
        TimeoutError,
        urllib.error.URLError,
        ValueError,
    ) as error:
        logger.warning(
            "agent_tool_error intent=%s error_type=%s",
            intent,
            type(error).__name__,
        )
        body = _response(
            success=False,
            intent=intent,
            answer="The information service could not complete this lookup. Please try again.",
            data={"error": "upstream_service_error"},
            started=started,
        )
        logger.info("agent_response success=false intent=%s", intent)
        return JSONResponse(status_code=502, content=body)

    body = _response(
        success=True,
        intent=intent,
        answer=answer,
        data=structured,
        started=started,
    )
    logger.info("agent_response success=true intent=%s", intent)
    return JSONResponse(status_code=200, content=body)


@app.get("/health")
def health() -> dict[str, str]:
    """Return a lightweight readiness check."""
    return {"status": "ok"}


@app.get("/")
def home() -> dict[str, Any]:
    """Describe the available API routes when the base URL is opened."""
    return {
        "message": "Agent API is running.",
        "endpoints": {
            "query_in_browser": "/query?question=weather%20in%20Hyderabad",
            "query_post": "/query",
            "interactive_docs": "/docs",
            "health": "/health",
        },
        "examples": [
            "weather in Hyderabad",
            "latest news about cricket",
            "universities in India",
        ],
    }


@app.post("/query", response_model=QueryResponse)
def query_agent(request: QueryRequest) -> JSONResponse:
    """Route a natural-language question to the Exercise 7 agent."""
    return _run_agent_query(request.question)


@app.get("/query", response_model=QueryResponse)
def query_agent_from_browser(
    question: str = Query(
        ...,
        min_length=1,
        max_length=200,
        examples=["weather in Hyderabad"],
    ),
) -> JSONResponse:
    """Allow a question to be tested directly from a browser address bar."""
    return _run_agent_query(question)
