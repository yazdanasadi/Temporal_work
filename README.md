# Learning Temporal For Hawki RAG

These are my notes for learning Temporal with a tiny Python example, then
mapping the idea to the real `hawki-rag` pipeline.

The main thing I want to understand:

```text
Laravel starts the work.
Temporal remembers the workflow.
Workers do the actual work.
Qdrant stores vectors.
Neo4j stores graph data.
PostgreSQL stores app metadata and Temporal state.
```

## The Simple Idea

Temporal is not the scraper, converter, vector database, or Laravel app.

Temporal is the coordinator.

It remembers:

```text
scraping started
scraping finished
conversion started
conversion finished
ingestion started
ingestion finished
```

If a worker dies, Temporal still remembers the last completed step.

## The Demo In This Repo

This playground uses fake jobs:

```text
Job 3 -> Job 2 -> Job 1
```

That maps to the real RAG pipeline like this:

```text
Job 3 = scraper phase
Job 2 = converter phase
Job 1 = ingestion phase
```

The demo is intentionally simple:

```text
Job 3 takes a name and creates a number.
Job 2 doubles the number.
Job 1 formats the final result.
```

For example, `Temporal learner` has length `16`, so:

```text
Job 3 returns 16
Job 2 returns 32
Job 1 returns "Final result for Temporal learner: 32"
```

## Run It

Start Temporal:

```bash
docker compose up -d
```

Install dependencies:

```bash
uv sync
```

Run everything in one command:

```bash
uv run python -m temporal_hello.run_once
```

This starts temporary workers, runs one workflow, prints the result, then exits.

Useful debug version:

```bash
LOG_LEVEL=DEBUG uv run python -m temporal_hello.run_once
```

Open Temporal UI:

```text
http://localhost:8080
```

Stop Temporal:

```bash
docker compose down
```

## Run It Like Real Workers

In real life, workers keep running and wait for work.

Open separate terminals:

```bash
uv run python -m temporal_hello.worker_job1
uv run python -m temporal_hello.worker_job2
uv run python -m temporal_hello.worker_job3
```

Then start a workflow:

```bash
uv run python -m temporal_hello.starter Alice
```

Now check Temporal UI. Search for `JobChainWorkflow`.

For `Alice`, the result should be:

```text
Alice length = 5
Job 2 doubles it = 10
Final result for Alice: 10
```

## What To Inspect In Temporal UI

Open the workflow run and inspect the history.

The important events are:

```text
WorkflowExecutionStarted
ActivityTaskScheduled: job_3_pick_number
ActivityTaskCompleted: job_3_pick_number
ActivityTaskScheduled: job_2_double_number
ActivityTaskCompleted: job_2_double_number
ActivityTaskScheduled: job_1_format_result
ActivityTaskCompleted: job_1_format_result
WorkflowExecutionCompleted
```

That is the whole chain.

If a workflow is stuck at:

```text
WorkflowTaskScheduled
```

then the workflow worker is not running. Start:

```bash
uv run python -m temporal_hello.worker_job1
```

The browser console may show video codec warnings from Temporal UI. Those are
not workflow problems.

## The Four Temporal Words

### Workflow

The durable plan.

In this repo:

```text
temporal_hello/workflows.py
```

The workflow says:

```text
run Job 3
then run Job 2
then run Job 1
return the result
```

In `hawki-rag`, the workflow should say:

```text
run scraper phase
then run converter phase
then run ingestion phase
mark source ready
```

### Activity

The real work.

In this repo:

```text
temporal_hello/activities.py
```

In `hawki-rag`, activities should do things like:

```text
call external scraper service
call external converter service
read markdown files
chunk text
create embeddings
write to Qdrant
write to Neo4j
update PostgreSQL metadata
```

### Worker

A process/container that polls Temporal and runs workflow/activity code.

In this repo:

```text
worker_job1.py
worker_job2.py
worker_job3.py
```

In `hawki-rag`, workers should probably be separate containers:

```text
workflow worker
scraper adapter worker
converter adapter worker
ingestion worker
```

### Task Queue

A named mailbox.

The workflow puts work into a task queue. A worker listens to that task queue.

Example:

```text
chain-job-3-task-queue -> worker_job3.py
chain-job-2-task-queue -> worker_job2.py
chain-job-1-task-queue -> worker_job1.py
```

For `hawki-rag`:

```text
rag-workflow-task-queue
rag-scraper-task-queue
rag-converter-task-queue
rag-ingestion-task-queue
```

## How This Maps To Hawki RAG

The real pipeline should be simple:

```text
Laravel
  -> starts IngestSourceWorkflow

IngestSourceWorkflow
  -> scrape_source activity
  -> inspect_and_convert_files activity
  -> ingest_markdown_files activity
  -> mark_source_ready activity
```

The scraper and converter are external services, outside the RAG repo.

So the Temporal activities in `hawki-rag` are adapters:

```text
scrape_source activity
  -> calls external scraper service
  -> waits/polls until scraper finishes
  -> returns small status

inspect_and_convert_files activity
  -> calls external converter service
  -> waits/polls until converter finishes
  -> returns small status

ingest_markdown_files activity
  -> reads markdown
  -> chunks text
  -> creates embeddings
  -> writes Qdrant
  -> writes Neo4j
  -> updates PostgreSQL
```

Workers should not call each other directly.

Do this:

```text
scraper activity returns to workflow
workflow schedules converter activity
converter activity returns to workflow
workflow schedules ingestion activity
```

Not this:

```text
scraper calls converter
converter calls ingestion
```

The workflow is the thing that controls the order.

## Shared Storage

The scraper and converter services are outside the RAG repo, so they need a
common handoff place.

Use shared storage:

```text
/shared/sources/{source_id}/raw/
/shared/sources/{source_id}/markdown/
/shared/sources/{source_id}/ingest/manifest.json
```

Or object storage if the services live in different deployments:

```text
s3://hawki-rag/sources/{source_id}/raw/
s3://hawki-rag/sources/{source_id}/markdown/
```

Temporal should not carry big file contents.

Good Temporal payload:

```text
source_id = "source-123"
raw_dir = "/shared/sources/source-123/raw"
markdown_dir = "/shared/sources/source-123/markdown"
files_found = 42
markdown_files_created = 37
```

Bad Temporal payload:

```text
full PDF content
full markdown content
all chunks
embedding vectors
large HTML pages
```

## Who Stores What

### Temporal + PostgreSQL

Temporal uses PostgreSQL to store workflow state:

```text
workflow history
activity retries
timers
task queue state
schedules
namespace data
```

Do not write app data directly into Temporal tables.

### Laravel + PostgreSQL

Laravel stores app metadata:

```text
sources
documents
users
workflow IDs
schedule IDs
ingestion status
etag / last_modified / content_hash
document versions
```

Use separate databases or schemas if possible:

```text
temporal
hawki_rag
```

### Qdrant

Qdrant stores vectors:

```text
chunk embeddings
semantic-search payloads
source_id
document_id
chunk_id
version
```

When a URL changes, old vectors for that document should be replaced, not
duplicated.

### Neo4j

Neo4j stores graph data:

```text
entities
relationships
document links
source graph
knowledge graph
```

Use stable IDs and upsert/merge style writes so retries do not create duplicate
nodes.

## Scheduling

Temporal can start workflows daily, weekly, or monthly.

Create a daily schedule:

```bash
uv run python -m temporal_hello.schedule daily --name docs-site --trigger-now --replace
```

Weekly or monthly:

```bash
uv run python -m temporal_hello.schedule weekly --name docs-site --replace
uv run python -m temporal_hello.schedule monthly --name docs-site --replace
```

Delete a schedule:

```bash
uv run python -m temporal_hello.schedule daily --schedule-id job-chain-daily --delete-only
```

In `hawki-rag`, Laravel should create/update/delete Temporal schedules when an
admin configures source refresh.

Example:

```text
source URL = https://example.com/docs
refresh = daily
schedule ID = hawki-rag-refresh-docs-site
workflow = IngestSourceWorkflow
```

## Keeping RAG Fresh

A scheduled workflow should do this:

```text
1. Scraper checks source URL.
2. Scraper detects changed/new files.
3. Converter updates .md files.
4. Ingestion replaces old Qdrant chunks/vectors.
5. Ingestion updates Neo4j graph data.
6. PostgreSQL metadata is updated.
7. RAG search uses fresh content.
```

Useful metadata:

```text
source_url
last_scraped_at
etag
last_modified
content_hash
document_version
temporal_workflow_id
temporal_schedule_id
index_status
```

## Reliability Rules

Use retries and timeouts for activities.

Good retry targets:

```text
external scraper API calls
external converter API calls
file/object storage operations
embedding calls
Qdrant writes
Neo4j writes
PostgreSQL metadata updates
```

Activities should be idempotent.

That means if Temporal retries an activity, it should not create duplicate
vectors, duplicate graph nodes, or broken file state.

Keep side effects in activities, not workflows.

Workflow code should mostly do this:

```text
decide order
schedule activities
wait for results
handle failure/cancel
return final state
```

Activity code should do this:

```text
call APIs
read/write files
write Qdrant
write Neo4j
update PostgreSQL
```

## Important Files In This Playground

| File | What it teaches |
| --- | --- |
| `temporal_hello/workflows.py` | How a workflow controls the order |
| `temporal_hello/activities.py` | How real work is registered as activities |
| `temporal_hello/worker_job1.py` | Workflow worker + Job 1 worker |
| `temporal_hello/worker_job2.py` | Job 2 worker |
| `temporal_hello/worker_job3.py` | Job 3 worker |
| `temporal_hello/starter.py` | Starts one workflow |
| `temporal_hello/schedule.py` | Creates daily/weekly/monthly schedules |
| `temporal_hello/task_queues.py` | Names of the task queues |
| `temporal_hello/models.py` | Typed payloads passed between steps |
| `temporal_hello/run_once.py` | Runs the whole demo in one command |

## My Final Mental Model

```text
Laravel = button/API/admin control
Temporal = reliable memory and coordinator
Workflow = plan
Activity = real work
Worker = container that runs work
Task queue = mailbox
PostgreSQL = app metadata + Temporal persistence
Qdrant = vectors
Neo4j = graph
External scraper = scraping service
External converter = file-to-markdown service
```

Temporal replaces RabbitMQ for this orchestration use case.

The main win is not just queueing. The main win is that Temporal remembers the
whole process and can continue after failures.
