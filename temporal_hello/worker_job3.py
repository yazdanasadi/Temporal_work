from __future__ import annotations

import asyncio

from temporal_hello.activities import pick_starting_number
from temporal_hello.task_queues import JOB_3_TASK_QUEUE
from temporal_hello.worker_utils import run_activity_worker


async def main() -> None:
    await run_activity_worker(
        task_queue=JOB_3_TASK_QUEUE,
        activities=[pick_starting_number],
        label="Job 3 worker",
    )


if __name__ == "__main__":
    asyncio.run(main())
