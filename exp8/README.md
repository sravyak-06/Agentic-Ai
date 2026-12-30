# Exercise 8: Deploying and Evaluating an Agent

This FastAPI service exposes the Exercise 7 web-lookup agent as an HTTP API.
It routes questions about weather, news, and universities to the existing
agent tools, returns structured JSON, and logs each request and response.

## Run locally

From the workspace root:

```powershell
python -m pip install -r exp8\requirements.txt
python -m uvicorn exp8.main:app --reload
```

The service runs at `http://127.0.0.1:8000`. Open
`http://127.0.0.1:8000/docs` to try the endpoint in a browser. Use Ctrl+C to
stop the server. Weather, news, and university lookups require an internet
connection. Weather and news use the Exercise 7 agent's keyless APIs by
default; optional API keys may be configured in
`exp7_web_lookup_agent\.env`.

Opening `http://127.0.0.1:8000/` lists the available endpoints and examples.
For a quick browser-address-bar test, visit
`http://127.0.0.1:8000/query?question=weather%20in%20Hyderabad`.

## Send a query

PowerShell command-line example:

```powershell
Invoke-RestMethod `
  -Uri http://127.0.0.1:8000/query `
  -Method Post `
  -ContentType "application/json" `
  -Body '{"question":"latest news about cricket"}'
```

Request JSON:

```json
{"question": "universities in India"}
```

The response contains:

- `success`: whether the lookup completed
- `intent`: the selected tool (`weather`, `news`, `university`, or `unsupported`)
- `answer`: a human-readable summary or guidance
- `data`: structured results from the selected tool
- `evaluation`: heuristic relevance, latency in milliseconds, and an
  `accuracy_score` of `null` because no reference answer is provided

Unsupported questions and missing details return guidance in the same JSON
shape. Upstream service errors return HTTP 502 and a safe structured error.
`/health` is a lightweight readiness check. FastAPI provides interactive
request documentation at `/docs`.

The server logs each HTTP request and response, along with the routed intent
and whether the agent succeeded. Relevance is a simple supported-intent
heuristic, not a semantic relevance or factual accuracy measurement.

## Run tests

```powershell
python -m pytest exp8\test_main.py
```
