from __future__ import annotations

import argparse
import asyncio

from temporalio.client import (
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleOverlapPolicy,
    SchedulePolicy,
    ScheduleSpec,
)
from temporalio.service import RPCError, RPCStatusCode

from temporal_hello.config import configure_logging, connect_client, get_logger
from temporal_hello.models import ChainInput
from temporal_hello.task_queues import WORKFLOW_TASK_QUEUE
from temporal_hello.workflows import JobChainWorkflow

CRON_BY_FREQUENCY = {
    "daily": "0 0 * * *",
    "weekly": "0 0 * * 0",
    "monthly": "0 0 1 * *",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a Temporal schedule.")
    parser.add_argument("frequency", choices=CRON_BY_FREQUENCY)
    parser.add_argument("--name", default="Scheduled Temporal source")
    parser.add_argument("--schedule-id")
    parser.add_argument("--delete-only", action="store_true")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--trigger-now", action="store_true")
    return parser.parse_args()


async def main() -> None:
    configure_logging()
    logger = get_logger("schedule")
    args = parse_args()
    schedule_id = args.schedule_id or f"job-chain-{args.frequency}"
    client = await connect_client()

    if args.delete_only:
        logger.info("Deleting schedule_id=%s", schedule_id)
        await client.get_schedule_handle(schedule_id).delete()
        print(f"Deleted schedule: {schedule_id}")
        return

    if args.replace:
        try:
            logger.info("Replacing schedule_id=%s", schedule_id)
            await client.get_schedule_handle(schedule_id).delete()
            print(f"Deleted existing schedule: {schedule_id}")
        except RPCError as err:
            if err.status != RPCStatusCode.NOT_FOUND:
                raise
            logger.info("No existing schedule found for schedule_id=%s", schedule_id)

    logger.info(
        "Creating schedule_id=%s frequency=%s cron=%s trigger_now=%s workflow_task_queue=%s",
        schedule_id,
        args.frequency,
        CRON_BY_FREQUENCY[args.frequency],
        args.trigger_now,
        WORKFLOW_TASK_QUEUE,
    )
    await client.create_schedule(
        schedule_id,
        Schedule(
            action=ScheduleActionStartWorkflow(
                JobChainWorkflow.run,
                ChainInput(name=args.name),
                id=schedule_id,
                task_queue=WORKFLOW_TASK_QUEUE,
            ),
            spec=ScheduleSpec(cron_expressions=[CRON_BY_FREQUENCY[args.frequency]]),
            policy=SchedulePolicy(overlap=ScheduleOverlapPolicy.SKIP),
        ),
        trigger_immediately=args.trigger_now,
    )

    print(f"Created schedule: {schedule_id}")
    print(f"Frequency: {args.frequency}")


if __name__ == "__main__":
    asyncio.run(main())
