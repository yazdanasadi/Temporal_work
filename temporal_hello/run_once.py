from __future__ import annotations

import asyncio

from temporalio.worker import Worker

from temporal_hello.activities import (
    double_number,
    format_result,
    pick_starting_number,
)
from temporal_hello.config import configure_logging, connect_client, get_logger
from temporal_hello.models import ChainInput
from temporal_hello.starter import make_workflow_id
from temporal_hello.task_queues import (
    JOB_1_TASK_QUEUE,
    JOB_2_TASK_QUEUE,
    JOB_3_TASK_QUEUE,
    WORKFLOW_TASK_QUEUE,
)
from temporal_hello.workflows import JobChainWorkflow


async def main() -> None:
    configure_logging()
    logger = get_logger("run_once")

    client = await connect_client()
    logger.info("Starting in-process workers for all task queues")
    async with (
        Worker(
            client,
            task_queue=WORKFLOW_TASK_QUEUE,
            workflows=[JobChainWorkflow],
        ),
        Worker(
            client,
            task_queue=JOB_1_TASK_QUEUE,
            activities=[format_result],
        ),
        Worker(
            client,
            task_queue=JOB_2_TASK_QUEUE,
            activities=[double_number],
        ),
        Worker(
            client,
            task_queue=JOB_3_TASK_QUEUE,
            activities=[pick_starting_number],
        ),
    ):
        workflow_id = make_workflow_id()
        logger.info(
            "Starting demo workflow_id=%s task_queue=%s",
            workflow_id,
            WORKFLOW_TASK_QUEUE,
        )
        result = await client.execute_workflow(
            JobChainWorkflow.run,
            ChainInput(name="Temporal learner"),
            id=workflow_id,
            task_queue=WORKFLOW_TASK_QUEUE,
        )
        logger.info("Demo workflow completed workflow_id=%s result=%s", workflow_id, result)

    print(f"Workflow ID: {workflow_id}")
    print(f"Result: {result.message}")


if __name__ == "__main__":
    asyncio.run(main())
