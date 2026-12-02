"""One-shot setup for the quiz-api project.

Creates every folder/file the project needs, then installs the
dependencies with uv. Run from the project root:

    uv run python setup.py

Safe to re-run: project files are rewritten, but your .env is never
overwritten.
"""

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Stub files `uv init` creates that clash with this project layout.
UV_INIT_LEFTOVERS = ("main.py", "hello.py")

ENV_CONTENT = """\
LLM_API_KEY=paste-your-real-key-here
LLM_MODEL=meituan/longcat-2.5
LLM_BASE_URL=https://ai-gateway.vercel.sh/v1
"""

FILES: dict[str, str] = {}

FILES["app/__init__.py"] = ""

FILES["app/config.py"] = '''\
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    llm_model: str = "meituan/longcat-2.5"
    llm_base_url: str = "https://ai-gateway.vercel.sh/v1"
    llm_api_key: str
    llm_temperature: float = 0.0
    llm_timeout: int = 60

    max_retries: int = 3
    retry_wait_min: float = 1.0
    retry_wait_max: float = 10.0


settings = Settings()
'''

FILES["app/models.py"] = '''\
from typing import Literal

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="Paste the full question here",
    )


class Answer(BaseModel):
    question_type: Literal["mcq", "short_answer"] = Field(
        description="'mcq' if the query contains listed options, 'short_answer' otherwise"
    )
    answer: str = Field(
        description=(
            "If mcq: exact text of the correct option. "
            "If short_answer: 1-3 sentence answer."
        )
    )


class ErrorResponse(BaseModel):
    error: str
    detail: str
'''

FILES["app/services.py"] = '''\
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from openai import APIConnectionError, APITimeoutError, RateLimitError
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings
from app.models import Answer

logger = logging.getLogger("quiz-app")

# Built once at module level.
_llm = ChatOpenAI(
    model=settings.llm_model,
    base_url=settings.llm_base_url,
    api_key=settings.llm_api_key,
    temperature=settings.llm_temperature,
    timeout=settings.llm_timeout,
    max_retries=0,
)

_structured_llm = _llm.with_structured_output(Answer)

SYSTEM_PROMPT = "\\n".join(
    [
        "You are a quiz assistant. The user will paste a question.",
        "Determine whether it is an MCQ (options like A/B/C/D) or a short-answer question.",
        "For MCQ: return the exact text of the correct option.",
        "For short answer: return a concise 1-3 sentence answer.",
    ]
)

_RETRYABLE = (RateLimitError, APIConnectionError, APITimeoutError)


@retry(
    retry=retry_if_exception_type(_RETRYABLE),
    stop=stop_after_attempt(settings.max_retries),
    wait=wait_exponential(multiplier=1, min=settings.retry_wait_min, max=settings.retry_wait_max),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
async def answer_query(query: str) -> Answer:
    """Call the LLM with structured output, retrying on transient errors."""
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=query),
    ]
    return await _structured_llm.ainvoke(messages)
'''

FILES["app/main.py"] = '''\
import logging

from fastapi import FastAPI, HTTPException
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
)

from app.models import Answer, QueryRequest
from app.services import answer_query

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("quiz-app")

app = FastAPI(title="MCQ & Short Answer API", version="1.0.0")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/answer", response_model=Answer)
async def answer(req: QueryRequest):
    try:
        return await answer_query(req.query)

    except AuthenticationError:
        logger.exception("LLM auth error")
        raise HTTPException(status_code=502, detail="Upstream authentication failed")

    except RateLimitError:
        logger.exception("LLM rate limited after retries")
        raise HTTPException(status_code=429, detail="Upstream rate limit exceeded")

    except (APIConnectionError, APITimeoutError):
        logger.exception("LLM connection/timeout after retries")
        raise HTTPException(status_code=503, detail="Upstream service unavailable")

    except Exception:
        logger.exception("Unexpected error answering query")
        raise HTTPException(status_code=500, detail="Internal server error")
'''

FILES["tests/test_health.py"] = '''\
from httpx import ASGITransport, AsyncClient

from app.main import app


async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
'''

FILES["pyproject.toml"] = '''\
[project]
name = "quiz-api"
version = "1.0.0"
description = "MCQ & Short Answer API"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.30",
    "langchain-openai>=0.2",
    "langchain-core>=0.3",
    "openai>=1.50",
    "pydantic-settings>=2.0",
    "tenacity>=8.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "httpx>=0.27",
    "ruff>=0.8",
]

[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
pythonpath = ["."]
'''

FILES[".github/workflows/ci.yml"] = '''\
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    env:
      LLM_API_KEY: ci-dummy-key
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          python-version: "3.12"
      - name: Install dependencies
        run: uv sync --extra dev
      - name: Lint
        run: uv run ruff check app tests
      - name: Tests
        run: uv run pytest
'''

FILES[".gitignore"] = '''\
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.env
dist/
'''

FILES["README.md"] = '''\
# quiz-api

MCQ & Short Answer API - FastAPI + LangChain structured output + Vercel AI Gateway.

## Setup

    uv run python setup.py

## Configure

Edit `.env` and set a real `LLM_API_KEY`.

## Run

    uv run uvicorn app.main:app --reload

Interactive docs: http://127.0.0.1:8000/docs

## Test / Lint

    uv run pytest
    uv run ruff check app tests
'''


def main() -> None:
    print(f"Setting up quiz-api in {ROOT}")

    removed = []
    for name in UV_INIT_LEFTOVERS:
        candidate = ROOT / name
        if candidate.exists():
            candidate.unlink()
            removed.append(name)
    if removed:
        print(f"removed uv init leftovers: {', '.join(removed)}")

    for rel_path, content in FILES.items():
        path = ROOT / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote {rel_path}")

    env_path = ROOT / ".env"
    if env_path.exists():
        print("kept your existing .env (never overwritten)")
    else:
        env_path.write_text(ENV_CONTENT, encoding="utf-8", newline="\n")
        print("wrote .env with a placeholder key - EDIT IT before real API calls")

    print()
    if shutil.which("uv"):
        print("running: uv sync --extra dev")
        try:
            subprocess.run(["uv", "sync", "--extra", "dev"], cwd=ROOT, check=True)
        except subprocess.CalledProcessError as exc:
            print(f"uv sync failed (exit {exc.returncode}); run manually: uv sync --extra dev")
    else:
        print("uv not found on PATH; install deps manually with: uv sync --extra dev")

    print()
    print("Setup complete. Next steps:")
    print("  1. Edit .env and paste your real LLM_API_KEY")
    print("  2. uv run uvicorn app.main:app --reload")
    print("  3. Open http://127.0.0.1:8000/docs and try POST /answer")
    print("  4. Tests: uv run pytest   |   Lint: uv run ruff check app tests")


if __name__ == "__main__":
    main()