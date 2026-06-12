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
        workflow.logger.info("Workflow started with input=%s", input)

        workflow.logger.info("Scheduling Job 3 on task queue %s", JOB_3_TASK_QUEUE)
        state = await workflow.execute_activity(
            pick_starting_number,
            input,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_3_TASK_QUEUE,
        )
        workflow.logger.info("Job 3 returned state=%s", state)

        workflow.logger.info("Scheduling Job 2 on task queue %s", JOB_2_TASK_QUEUE)
        state = await workflow.execute_activity(
            double_number,
            state,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_2_TASK_QUEUE,
        )
        workflow.logger.info("Job 2 returned state=%s", state)

        workflow.logger.info("Scheduling Job 1 on task queue %s", JOB_1_TASK_QUEUE)
        result = await workflow.execute_activity(
            format_result,
            state,
            start_to_close_timeout=ACTIVITY_TIMEOUT,
            retry_policy=ACTIVITY_RETRY_POLICY,
            task_queue=JOB_1_TASK_QUEUE,
        )
        workflow.logger.info("Workflow completed with result=%s", result)

        return result
