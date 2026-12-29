# Topic 12 — Build and Integrate Tool Responses in Code

A Python implementation of response envelopes, token budgeting, error classification, caching, guardrails and a 10-goal raw-versus-shaped comparison. A small FastAPI service exposes the demonstration over HTTP.

## Run locally

Python 3.10+:

    pip install -r requirements.txt
    python topic12.py
    python -m unittest discover -s tests -v
    uvicorn app:app --reload

Open the interactive API documentation at `/docs`.

## API endpoints

- `GET /` — service overview and useful endpoint paths.
- `GET /health` — health check used by Render.
- `POST /run` — execute the mock order-search tool and return its standard response envelope. Example JSON: `{"status":"shipped"}`. Use `null` to search all orders.
- `GET /ablation` — return the deterministic raw-versus-shaped comparison across 10 goals.
- `GET /logs` — return observer events, including cache hits.

## Assessment tasks

1. Response envelope: `ok`, `data`, `error` and `meta` fields.
2. Budgeted observations: estimate token count and truncate oversized responses with metadata.
3. Error taxonomy: retry transient errors with bounded exponential backoff; classify fatal and user-fixable errors.
4. Caching: reuse identical tool calls during the current process.
5. Ablation: compare raw and compact observations across ten deterministic goals.

## Guardrails

Maximum step count, per-call timeout, bounded retries, token budget, output validation and quarantine are included in the core module.

## Limitations and reflection

This is a teaching demonstration, not a production agent. The order-search tool is local mock data rather than a live external API. Token counting uses an approximate four-characters-per-token estimate, so real model usage may differ. The ablation evaluator checks whether the expected status string is visible; it is not an LLM-quality evaluation and does not prove that a model would answer correctly. The cache is in-memory and resets when the service restarts. Production use should add a model-specific tokenizer, real API adapters, cache expiry, authentication, rate limiting and real agent evaluation. The API makes the existing functionality accessible for demonstration; it does not add a dashboard UI.
