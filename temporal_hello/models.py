from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ChainInput:
    name: str


@dataclass(frozen=True)
class ChainState:
    name: str
    number: int
    description: str


@dataclass(frozen=True)
class ChainResult:
    name: str
    number: int
    message: str
