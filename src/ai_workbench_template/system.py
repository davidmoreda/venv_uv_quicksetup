from __future__ import annotations

import platform
from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeInfo:
    python: str
    system: str
    machine: str
    platform: str


def get_runtime_info() -> RuntimeInfo:
    return RuntimeInfo(
        python=platform.python_version(),
        system=platform.system(),
        machine=platform.machine(),
        platform=platform.platform(),
    )
