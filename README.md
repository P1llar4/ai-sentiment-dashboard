# Sentiment Intelligence
Full-stack CareerVerse AI Sentiment Dashboard. Upload UTF-8 CSV feedback or paste one response per line. FastAPI returns a job ID immediately; React polls for progress and displays Chart.js results. OpenAI structured outputs and Pydantic enforce positive/neutral/negative. Failed rows remain separate from sentiment counts.

## Local setup
Python 3.10+ and Node 22 recommended.
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt pytest
export OPENAI_API_KEY='your-key'
uvicorn backend.main:app --reload
```
In another terminal: `cd frontend && npm install && npm run dev`. Open the Vite URL. Never commit your API key. See `.env.example` for required variables; the example is documentation, not automatically loaded. `OPENAI_MODEL` defaults to `gpt-4o-mini`; choose a model supporting structured outputs.

## Docker and deployment
`docker build -t sentiment .` then `docker run --rm -p 8000:8000 --env-file .env sentiment` (copy `.env.example` to `.env` first and set your key). Open localhost:8000. On Render, connect the GitHub repository as a Docker web service or use the blueprint, set OPENAI_API_KEY as a secret, and deploy. Use the generated HTTPS URL for grading.

## Test
`python -m pytest`. Try `samples/customer_feedback.csv` and a batch containing blank rows. Confirm chart totals exclude errors, progress reaches completion, and filters work. Tests mock the provider; a real key is required for an end-to-end live run.

## Design and limitations
The async job worker uses a global semaphore of five provider calls; at most three active jobs and 30 retained jobs per process. Completed jobs expire after an hour on the next submission. Individual errors are isolated; provider SDK retries transient failures. Job data is held in memory, so use one server process; restarts discard jobs. Random job IDs are bearer-like, not authentication. This is a public grading demo, not a production multi-tenant service. Add authentication, per-user quotas, durable storage and a queue before exposing it broadly; configure provider spending limits. Upload limit checks are basic and should be enforced at the reverse proxy as well. Do not upload sensitive feedback. No confidence values are fabricated.

## Submission
Public repo URL, live HTTPS URL, and 2–5 actual screenshots (upload view and completed dashboard). Verify with the sample CSV before using a graded attempt.
