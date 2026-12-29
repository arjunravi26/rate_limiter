# Rate-limited job queue

Submit a JSON object, get a job ID back, and use that ID to check the result. The job itself is simulated. Each attempt sleeps for 1–5 seconds and has a 20% chance of failing.

The service uses FastAPI and SQLite. It runs four background workers in one Python process.

## Run locally

Use Python 3.12 and run these commands from the repository root.

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run the following commands.

```sh
python -m pip install -r requirements.txt
python -c "from pathlib import Path; Path('database').mkdir(exist_ok=True)"
python -m uvicorn main:app --workers 1
```

Open [the interactive API docs](http://127.0.0.1:8000/docs) or use the examples below. Keep Uvicorn at one process because startup recovery assumes that any job still marked as running was interrupted.

## Submit a job

In a second terminal, run this example with curl in Bash or use the same JSON in the interactive docs.

```sh
curl -s http://127.0.0.1:8000/jobs \
  -H 'Content-Type: application/json' \
  -d '{"client_id":"arjun","payload":{"file":"report.pdf"}}'
```

The response is a JSON string containing the job ID. The file name is just sample data. The worker doesn't read or upload a file.

```json
"9d061d6e-b7fb-4474-afa1-71035c05af61"
```

## Check the result

Replace the ID below with the one you received, without the quotes.

```sh
curl -s http://127.0.0.1:8000/jobs/9d061d6e-b7fb-4474-afa1-71035c05af61
```

```json
{
  "job_id": "9d061d6e-b7fb-4474-afa1-71035c05af61",
  "status": "done",
  "attempts": 1
}
```

The status is `queued`, `running`, `done` or `failed`. An unknown ID returns `404`. The attempt count goes up when an attempt finishes, so a job can be `running` with zero completed attempts.

## How do the two limits work?

If you submit three jobs for the same client, two can run together and the third waits. A different client can still use a free worker.

Each client can submit 10 jobs in a rolling 60-second window. Finishing a job frees a worker, but the submission still counts for the full 60 seconds. Extra requests get `429 Too Many Requests`.

A failed attempt goes back into the queue under the same ID. The three retry delays are 1, 2 and 4 seconds. A retry doesn't count as a new submission. After four unsuccessful attempts, the job stays `failed`.

## Quick manual checks

- Submit 11 jobs in under a minute with a fresh client ID. Expect 10 IDs and one `429`. Switch client IDs and try again.
- Submit several jobs, stop the server while they're running, then restart it from the same directory. Look up the original IDs. The service keeps the queue in `database/jobs.db`.
- Request `GET /jobs/missing` and check for a `404`.

See [NOTES.md](NOTES.md) for the scheduling decisions and the limitation of restart recovery.
