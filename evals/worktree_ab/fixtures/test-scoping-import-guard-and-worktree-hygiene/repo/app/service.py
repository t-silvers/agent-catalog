"""Service configuration helper."""

DEFAULT_BIND = ("127.0.0.1", 18765)


def bind_address() -> tuple[str, int]:
    return DEFAULT_BIND
