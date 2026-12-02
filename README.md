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
