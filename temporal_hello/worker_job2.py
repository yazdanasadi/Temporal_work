from __future__ import annotations

import asyncio

from temporal_hello.activities import double_number
from temporal_hello.task_queues import JOB_2_TASK_QUEUE
from temporal_hello.worker_utils import run_activity_worker


async def main() -> None:
    await run_activity_worker(
        task_queue=JOB_2_TASK_QUEUE,
        activities=[double_number],
        label="Job 2 worker",
    )


if __name__ == "__main__":
    asyncio.run(main())
