from __future__ import annotations

from temporalio import activity

from temporal_hello.models import ChainInput, ChainResult, ChainState


@activity.defn(name="job_3_pick_number")
async def pick_starting_number(input: ChainInput) -> ChainState:
    cleaned_name = input.name.strip()
    if not cleaned_name:
        raise ValueError("name must not be blank")

    number = len(cleaned_name)
    activity.logger.info("Job 3 picked %s for %s", number, cleaned_name)
    return ChainState(
        name=cleaned_name,
        number=number,
        description=f"Job 3 used the length of {cleaned_name!r}",
    )


@activity.defn(name="job_2_double_number")
async def double_number(state: ChainState) -> ChainState:
    doubled_number = state.number * 2
    activity.logger.info("Job 2 doubled %s to %s", state.number, doubled_number)
    return ChainState(
        name=state.name,
        number=doubled_number,
        description=f"{state.description}; Job 2 doubled it",
    )


@activity.defn(name="job_1_format_result")
async def format_result(state: ChainState) -> ChainResult:
    message = f"Final result for {state.name}: {state.number}"
    activity.logger.info("Job 1 formatted final message: %s", message)
    return ChainResult(name=state.name, number=state.number, message=message)
