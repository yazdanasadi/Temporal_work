from __future__ import annotations

import asyncio

from temporalio.worker import Worker

from temporal_hello.activities import format_result
from temporal_hello.config import configure_logging, connect_client, get_logger
from temporal_hello.task_queues import JOB_1_TASK_QUEUE, WORKFLOW_TASK_QUEUE
from temporal_hello.worker_utils import run_workers
from temporal_hello.workflows import JobChainWorkflow


async def main() -> None:
    configure_logging()
    logger = get_logger("worker_job1")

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

    logger.info(
        "Workflow worker listening on task_queue=%s workflow=%s",
        WORKFLOW_TASK_QUEUE,
        JobChainWorkflow.__name__,
    )
    logger.info(
        "Job 1 worker listening on task_queue=%s activity=%s",
        JOB_1_TASK_QUEUE,
        format_result.__name__,
    )
    await run_workers(workflow_worker, job_1_worker)


if __name__ == "__main__":
    asyncio.run(main())
