# Topic 12 — Build and Integrate Tool Responses in Code

A local Python implementation of response envelopes, token budgeting, error classification, caching, guardrails and a 10-goal raw-versus-shaped comparison.

## Run
Python 3.10+; no API key required.

    python topic12.py
    python -m unittest discover -s tests -v

## Tasks
1. Response envelope: ok, data, error and meta fields.
2. Budgeted observations: estimate token count and truncate oversized responses with metadata.
3. Error taxonomy: retry transient errors with bounded exponential backoff; classify fatal and user-fixable errors.
4. Caching: reuse identical tool calls during the current process.
5. Ablation: compare raw and compact observations across ten deterministic goals.

## Guardrails
Maximum step count, per-call timeout, bounded retries, token budget, output validation and quarantine are included in the core module.

## Limitations
Token counting is an approximate four-characters-per-token estimate. The order tool is a local mock. The ablation evaluator checks whether the expected status string is visible; it is not an LLM-quality evaluation. Production use should add a model-specific tokenizer, real API adapters, cache expiry and real agent evaluation.
