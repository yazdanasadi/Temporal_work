from __future__ import annotations

import logging
import os

from temporalio.client import Client

DEFAULT_TEMPORAL_ADDRESS = "localhost:7233"


def configure_logging() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(levelname)s:%(name)s:%(message)s",
    )


async def connect_client() -> Client:
    return await Client.connect(os.getenv("TEMPORAL_ADDRESS", DEFAULT_TEMPORAL_ADDRESS))
