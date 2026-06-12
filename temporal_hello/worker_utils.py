from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from temporalio.worker import Worker

from temporal_hello.config import configure_logging, connect_client


async def run_workers(*workers: Worker) -> None:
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

    print(f"{label} listening on task queue: {task_queue}")
    await worker.run()
