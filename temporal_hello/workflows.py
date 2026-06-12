from __future__ import annotations

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

from temporal_hello.activities import (
    double_number,
    format_result,
    pick_starting_number,
)
from temporal_hello.models import ChainInput, ChainResult
from temporal_hello.task_queues import (
    JOB_1_TASK_QUEUE,
    JOB_2_TASK_QUEUE,
    JOB_3_TASK_QUEUE,
)

ACTIVITY_TIMEOUT = timedelta(seconds=10)
ACTIVITY_RETRY_POLICY = RetryPolicy(
    initial_interval=timedelta(seconds=1),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=10),
    maximum_attempts=3,
)


@workflow.defn
class JobChainWorkflow:
    @workflow.run
    async def run(self, input: ChainInput) -> ChainResult:
        workflow.logger.info("Chain workflow started for %s", input.name)

        state = await workflow.execute_activity(
            pick_starting_number,
            input,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_3_TASK_QUEUE,
        )
        workflow.logger.info("Job 3 completed with %s", state)

        state = await workflow.execute_activity(
            double_number,
            state,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_2_TASK_QUEUE,
        )
        workflow.logger.info("Job 2 completed with %s", state)

        result = await workflow.execute_activity(
            format_result,
            state,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_1_TASK_QUEUE,
        )
        workflow.logger.info("Job 1 completed with %s", result)

        return result
