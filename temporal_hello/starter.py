from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone

from temporal_hello.config import configure_logging, connect_client, get_logger
from temporal_hello.models import ChainInput
from temporal_hello.task_queues import WORKFLOW_TASK_QUEUE
from temporal_hello.workflows import JobChainWorkflow


def make_workflow_id() -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
    return f"job-chain-{timestamp}"


async def main() -> None:
    configure_logging()
    logger = get_logger("starter")
    name = sys.argv[1] if len(sys.argv) > 1 else "Temporal learner"
    client = await connect_client()

    workflow_id = make_workflow_id()
    logger.info(
        "Starting workflow_id=%s task_queue=%s name=%s",
        workflow_id,
        WORKFLOW_TASK_QUEUE,
        name,
    )
    result = await client.execute_workflow(
        JobChainWorkflow.run,
        ChainInput(name=name),
        id=workflow_id,
        task_queue=WORKFLOW_TASK_QUEUE,
    )
    logger.info("Workflow completed workflow_id=%s result=%s", workflow_id, result)

    print(f"Workflow ID: {workflow_id}")
    print(f"Result: {result.message}")


if __name__ == "__main__":
    asyncio.run(main())
