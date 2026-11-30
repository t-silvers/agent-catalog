"""Simulated heavy optional ML SDK that must never import during fast unit tests."""

IMPORT_SENTINEL = "heavy_sdk_loaded"


class HeavyClient:
    def score(self, value: int) -> int:
        return value * 2
