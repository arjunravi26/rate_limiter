# Implementation notes

I split the problem into two questions. Can this client submit another job? And if the job is already in the queue, can it run now?

That distinction matters when a client sends three requests together. All three can be accepted, but only two can start. The third waits in SQLite. If another client submits a job while those two are running, a free worker can pick it up without waiting for the first client.

## Two decisions

### Keep the queue in one SQLite table

An in-memory queue would have been easy to start with, but I’d still need to save the jobs somewhere and rebuild the queue after a restart. Each row in `job_queue` holds the payload, status, submission time and retry time. The submission timestamp also gives me the 60-second window without a separate counter.

The tricky case is two requests arriving when a client has already submitted nine jobs. If both read the count before either inserts, both could get through. In `insert()`, I use `BEGIN IMMEDIATE` before counting and keep the insert in that transaction. I use the same approach in `claim_job()` when picking a job and marking it as running. The transaction ends before the worker starts sleeping.

The trade-off is that SQLite only lets one writer through at a time. Keeping those transactions short matters because the API and all four workers share the file.

### Save the retry time instead of making the worker wait

Sleeping inside the worker would tie it up for the entire delay. If all four workers were waiting to retry, a new job would have to wait too.

Instead, `finish_job()` sets the job back to `QUEUED` and writes the earliest retry time to `run_at`. The worker can take another job straight away. The delay also survives a restart. After 1, 2 or 4 seconds the job is eligible again. It may wait longer if all the workers are busy.

## One thing that can go wrong

On startup, the service puts every `RUNNING` job back in the queue. This assumes the previous process has stopped. If a second server starts against the same database, it can requeue a job the first server is still working on. Both servers could then run that job.

For a simulated sleep, that costs a few seconds. If the job sent an email, the recipient could get it twice. That’s why the run command uses one Uvicorn process.

## With another day

I’d start with a test that stops a worker halfway through a job. Then I’d give each claim a unique ID and an expiry time. A live worker could renew its claim, and another worker could take over only after it expired. I’d also check the claim ID before saving the result so a late worker couldn’t overwrite a newer attempt.

That would improve recovery. For work like sending an email, I’d still use the job ID to guard against repeating the same action.
