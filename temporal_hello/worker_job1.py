from __future__ import annotations

import asyncio

from temporalio.worker import Worker

from temporal_hello.activities import format_result
from temporal_hello.config import configure_logging, connect_client
from temporal_hello.task_queues import JOB_1_TASK_QUEUE, WORKFLOW_TASK_QUEUE
from temporal_hello.worker_utils import run_workers
from temporal_hello.workflows import JobChainWorkflow


async def main() -> None:
    configure_logging()

    client = await connect_client()
    workflow_worker = Worker(
        client,
        task_queue=WORKFLOW_TASK_QUEUE,
        workflows=[JobChainWorkflow],
    )
    job_1_worker = Worker(
        client,
        task_queue=JOB_1_TASK_QUEUE,
        activities=[format_result],
    )

    print(f"Workflow worker listening on task queue: {WORKFLOW_TASK_QUEUE}")
    print(f"Job 1 worker listening on task queue: {JOB_1_TASK_QUEUE}")
    await run_workers(workflow_worker, job_1_worker)


if __name__ == "__main__":
    asyncio.run(main())
