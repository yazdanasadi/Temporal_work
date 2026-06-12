# Temporal For Hawki RAG

This directory is a small Temporal Python lab for learning how to orchestrate
dependent background jobs. The same pattern is useful for a RAG system like
`hawki-rag`, where ingestion usually has ordered steps.

```text
crawl/load document -> chunk text -> embed/index chunks
```

The sample code uses simple names:

```text
Job 3 -> Job 2 -> Job 1
```

Think of them as placeholders for real RAG jobs:

| Sample job | RAG equivalent |
| --- | --- |
| Job 3 creates a number | Fetch/load source document |
| Job 2 doubles it | Parse/chunk/clean content |
| Job 1 formats the result | Store embeddings / update index |

## Why Temporal Matters For RAG

Temporal is useful when a RAG pipeline has work that must survive crashes,
retries, restarts, and long waits.

Important RAG use cases:

- document ingestion
- web crawling
- file parsing
- chunk generation
- embedding creation
- vector-store indexing
- retrying failed API calls
- tracking where each document is in the pipeline
- resuming after a worker/container restart

The key idea:

```text
Workflow = durable plan
Activity = real work
Worker = process that runs the work
Task queue = mailbox for a worker type
```

## Local Quick Start

Start Temporal:

```bash
docker compose up -d
```

Install Python dependencies:

```bash
uv sync
```

Run the full demo in one process:

```bash
uv run python -m temporal_hello.run_once
```

Show more logs:

```bash
LOG_LEVEL=DEBUG uv run python -m temporal_hello.run_once
```

Open the Temporal UI:

```text
http://localhost:8080
```

Temporal API:

```text
localhost:7233
```

Stop Temporal:

```bash
docker compose down
```

## Run Workers Separately

Use this mode to watch the chain of events in the Temporal UI.

Open one terminal per command:

```bash
uv run python -m temporal_hello.worker_job1
uv run python -m temporal_hello.worker_job2
uv run python -m temporal_hello.worker_job3
uv run python -m temporal_hello.starter Alice
```

Then open `http://localhost:8080` and inspect the `JobChainWorkflow` history.

## Scheduled Runs

Temporal can start workflows on a schedule. That is useful for keeping RAG
sources fresh when URLs change over time.

Create a daily schedule:

```bash
uv run python -m temporal_hello.schedule daily --name docs-site --trigger-now --replace
```

Create weekly or monthly schedules:

```bash
uv run python -m temporal_hello.schedule weekly --name docs-site
uv run python -m temporal_hello.schedule monthly --name docs-site
```

Use `--replace` when changing an existing source from daily to weekly/monthly.

Delete a schedule:

```bash
uv run python -m temporal_hello.schedule daily --schedule-id job-chain-daily --delete-only
```

In `hawki-rag`, Laravel can create these schedules when an admin configures a
source:

```text
source URL = https://example.com/docs
refresh = daily / weekly / monthly
Temporal schedule starts IngestSourceWorkflow
```

Recommended refresh flow:

```text
1. Temporal schedule starts IngestSourceWorkflow.
2. Scraper checks the URL and writes new/changed files to the shared volume.
3. Converter scans the shared volume and creates/updates .md files.
4. Ingestion worker re-indexes changed .md files.
5. Old indexed chunks for updated URLs are replaced or marked stale.
6. RAG search now uses the latest ingested content.
```

For freshness, store enough metadata in the RAG app database to compare changes:

```text
source_url
last_scraped_at
content_hash / etag / last_modified
workflow_id
document_version
index_status
```

Temporal owns the schedule and workflow history. The RAG app owns URL metadata,
document versions, and index status. Use one stable schedule ID per source, for
example `hawki-rag-refresh-docs-site`.

## Important Files

| File | Purpose |
| --- | --- |
| `temporal_hello/starter.py` | Starts a workflow execution |
| `temporal_hello/workflows.py` | Defines the durable order of jobs |
| `temporal_hello/activities.py` | Defines the actual job functions |
| `temporal_hello/worker_job1.py` | Runs workflow tasks and Job 1 activity tasks |
| `temporal_hello/worker_job2.py` | Runs Job 2 activity tasks |
| `temporal_hello/worker_job3.py` | Runs Job 3 activity tasks |
| `temporal_hello/models.py` | Typed payloads passed between jobs |
| `temporal_hello/schedule.py` | Creates daily, weekly, or monthly workflow schedules |
| `temporal_hello/task_queues.py` | Task queue names |
| `docker-compose.yml` | Local Temporal Server stack |

## What PostgreSQL Does

PostgreSQL is Temporal's durable database.

It stores:

- workflow executions
- workflow event history
- activity state
- retry state
- timers
- namespaces
- task queue metadata

For `hawki-rag`, this is the important part: if an ingestion worker dies after
chunking but before embedding, Temporal still knows what already happened.
When the worker comes back, the workflow can continue from the stored history.

This database belongs to Temporal Server. Your RAG app should store its own
documents, markdown files, chunks, embeddings, and indexes in the RAG storage
layer, not inside Temporal's PostgreSQL database.

## What Elasticsearch Does

Elasticsearch is used by Temporal for visibility/search in this local Compose
setup.

It helps the UI and CLI list/filter workflow executions by fields like:

- `WorkflowId`
- `WorkflowType`
- `ExecutionStatus`
- `StartTime`
- `CloseTime`
- `TaskQueue`


## What Namespaces Do

A Temporal namespace is a workspace for workflows. we are using `default` here but for my RAG system, useful namespaces are something like:

```text
hawki-rag-dev
hawki-rag-staging
hawki-rag-prod
```

Namespaces isolate workflow runs and can have different retention settings.
The local `default` namespace has a short retention period, so completed workflow history is not kept forever.

## How This Maps To Hawki RAG

For `hawki-rag`, think of Temporal as the durable coordinator for this pipeline:

```text
scraper worker -> file inspector/converter worker -> ingestion worker
```

In Temporal terms:

```text
Workflow  = decides the order of the pipeline
Activity  = does one real piece of work
Worker    = process/container that runs activities
Task queue = route work to the correct worker type
```

A real workflow could look like this:

```text
IngestSourceWorkflow
  -> scrape_source activity
  -> inspect_and_convert_files activity
  -> ingest_markdown_files activity
  -> mark_source_ready activity
```

Each activity should run on the worker that owns that job:

```text
scraper-task-queue    -> scraper workers
converter-task-queue  -> converter workers
ingestion-task-queue  -> ingestion workers
```

The workflow does not scrape, convert, or ingest by itself. It only schedules
those activities and waits for their results.

Recommended data flow:

```text
1. Client starts IngestSourceWorkflow with a source URL/config.
2. Workflow schedules scrape_source on scraper-task-queue.
3. Scraper worker writes every found file into a shared volume.
4. Scraper activity returns a small status, for example the source ID and shared-volume path.
5. Workflow schedules inspect_and_convert_files on converter-task-queue.
6. Converter worker scans the shared volume for PDFs, images, HTML, docs, and other files.
7. Converter worker creates .md files and writes them back into the shared volume.
8. Converter activity returns a small status, for example how many .md files were created.
9. Workflow schedules ingest_markdown_files on ingestion-task-queue.
10. Ingestion worker scans the shared volume for .md files, chunks, embeds, and indexes them.
11. Workflow completes with the final ingestion status.
```

Important Temporal pattern: workers still do not call each other directly.

```text
scraper worker   -> writes raw files to shared volume
workflow         -> schedules converter phase
converter worker -> scans shared volume and writes .md files
workflow         -> schedules ingestion phase
ingestion worker -> scans .md files and indexes them
```

In this design, the shared volume is the handoff point:

```text
shared-volume/
  source-123/
    raw/
      manual.pdf
      guide.docx
      page.html
      screenshot.png
    markdown/
      manual.md
      guide.md
      page.md
    ingest/
      manifest.json
```

The workflow only needs small phase results:

```text
ScrapeResult
  source_id = "source-123"
  raw_dir = "/shared/source-123/raw"
  files_found = 42

ConvertResult
  source_id = "source-123"
  markdown_dir = "/shared/source-123/markdown"
  markdown_files_created = 37

IngestionResult
  source_id = "source-123"
  documents_indexed = 37
```

This keeps the design simple:

```text
Temporal stores phase state and retry history.
The shared volume stores raw files and .md files.
The RAG/vector/search layer stores chunks, embeddings, and indexes.
```

If conversion becomes slow or huge later, you can split it:

```text
inspect_and_convert_files activity
  -> scans the shared volume
  -> converts files in batches
  -> writes .md files
```

Or, for maximum visibility per file:

```text
ConvertSourceWorkflow
  -> inspect_shared_volume activity
  -> start one ConvertFileWorkflow per file
```

But start with the simple phase-based version first.

Important rule: pass small references/status through Temporal, not huge files.

Good Temporal payloads:

```text
source_id = "source-123"
raw_dir = "/shared/source-123/raw"
markdown_dir = "/shared/source-123/markdown"
```

Avoid putting large HTML, markdown, chunks, or embeddings directly inside
workflow/activity return values. Store large data in your RAG storage layer and
pass IDs/paths through Temporal.

If one scrape creates many independent sources, use child workflows:

```text
IngestWebsiteWorkflow
  -> scrape_site activity
  -> start one IngestSourceWorkflow per source directory

IngestSourceWorkflow
  -> scrape_source activity
  -> inspect_and_convert_files activity
  -> ingest_markdown_files activity
```

This gives better visibility and retry control per source.

## Reliability Notes

Use Temporal for orchestration, reliability, and visibility.

The sample workflow already uses activity retries:

```text
maximum attempts: 3
backoff: exponential
```

For `hawki-rag`, use retries around flaky work:

- network requests
- LLM calls
- embedding API calls
- vector DB writes
- file downloads

Use timeouts for every activity, especially scraper and embedding calls. A stuck
request should become a visible Temporal failure or retry, not a silent hanging
worker.

Scale workers independently:

```text
more scraper workers    -> faster crawling
more converter workers  -> faster .md generation
more ingestion workers  -> faster chunk/embed/index work
```

Temporal stores the pipeline state:

```text
scrape scheduled
scrape completed
conversion scheduled
conversion completed
ingestion scheduled
ingestion completed
workflow completed
```

Your RAG storage stores the data:

```text
raw scraped files
.md files
chunks
embeddings
vector index records
document metadata
```

Keep side effects in activities, not workflows.

Good workflow code:

```text
decide the order of steps
wait for activities
handle success/failure
start child workflows
accept signals/cancellations
return final state
```

Good activity code:

```text
call the scraper service
read/write raw files
create .md files
chunk markdown
create embeddings
write to vector/search indexes
update document status
```
