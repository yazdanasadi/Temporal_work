from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from temporalio.worker import Worker

from temporal_hello.config import configure_logging, connect_client, get_logger


async def run_workers(*workers: Worker) -> None:
    get_logger("worker").info("Starting %s worker process(es)", len(workers))
    await asyncio.gather(*(worker.run() for worker in workers))


async def run_activity_worker(
    *,
    task_queue: str,
    activities: Sequence[Any],
    label: str,
) -> None:
    configure_logging()
    client = await connect_client()
    worker = Worker(client, task_queue=task_queue, activities=list(activities))

    activity_names = ", ".join(activity.__name__ for activity in activities)
    get_logger("worker").info(
        "%s listening on task_queue=%s activities=%s",
        label,
        task_queue,
        activity_names,
    )
    await worker.run()
