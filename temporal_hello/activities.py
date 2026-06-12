from __future__ import annotations

from temporalio import activity

from temporal_hello.models import ChainInput, ChainResult, ChainState


@activity.defn(name="job_3_pick_number")
async def pick_starting_number(input: ChainInput) -> ChainState:
    activity.logger.info("Job 3 started with input=%s", input)
    cleaned_name = input.name.strip()
    if not cleaned_name:
        activity.logger.error("Job 3 rejected blank name")
        raise ValueError("name must not be blank")

    number = len(cleaned_name)
    state = ChainState(
        name=cleaned_name,
        number=number,
        description=f"Job 3 used the length of {cleaned_name!r}",
    )
    activity.logger.info("Job 3 completed with output=%s", state)
    return state


@activity.defn(name="job_2_double_number")
async def double_number(state: ChainState) -> ChainState:
    activity.logger.info("Job 2 started with input=%s", state)
    doubled_number = state.number * 2
    next_state = ChainState(
        name=state.name,
        number=doubled_number,
        description=f"{state.description}; Job 2 doubled it",
    )
    activity.logger.info("Job 2 completed with output=%s", next_state)
    return next_state


@activity.defn(name="job_1_format_result")
async def format_result(state: ChainState) -> ChainResult:
    activity.logger.info("Job 1 started with input=%s", state)
    message = f"Final result for {state.name}: {state.number}"
    result = ChainResult(name=state.name, number=state.number, message=message)
    activity.logger.info("Job 1 completed with output=%s", result)
    return result
