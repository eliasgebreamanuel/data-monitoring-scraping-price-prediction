"""
Reusable method/function tracing: log call site (class or module, method name, args),
try/except around the body, and logger.exception on errors.
"""

from __future__ import annotations

import functools
import logging
from typing import Any, Callable, TypeVar

F = TypeVar("F", bound=Callable[..., Any])


def _stringify_arg(value: Any, max_str: int = 200) -> str:
    if isinstance(value, str):
        if len(value) > max_str:
            return f"<str len={len(value)}>"
        return repr(value)
    if isinstance(value, (bytes, bytearray)):
        return f"<{type(value).__name__} len={len(value)}>"
    if isinstance(value, dict) and len(value) > 20:
        return f"<dict len={len(value)}>"
    if isinstance(value, (list, tuple)) and len(value) > 30:
        return f"<{type(value).__name__} len={len(value)}>"
    try:
        s = repr(value)
        return s if len(s) <= max_str else s[:max_str] + "…"
    except Exception:
        return f"<{type(value).__name__}>"


def _is_likely_self(arg: Any) -> bool:
    if arg is None:
        return False
    if isinstance(arg, (str, int, float, bool, bytes, bytearray, type(None))):
        return False
    if isinstance(arg, (list, dict, tuple, set)):
        return False
    mod = getattr(type(arg), "__module__", "")
    if mod == "builtins":
        return False
    return True


def _call_context(fn: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[str, str, str]:
    qual = getattr(fn, "__qualname__", fn.__name__)
    method_name = fn.__name__
    if args and _is_likely_self(args[0]) and "." in qual:
        cls_name = args[0].__class__.__name__
        inner = args[1:]
    else:
        cls_name = (getattr(fn, "__module__", "") or "").split(".")[-1] or "module"
        inner = args
    parts = [_stringify_arg(a) for a in inner]
    for k, v in kwargs.items():
        parts.append(f"{k}={_stringify_arg(v)}")
    args_repr = "(" + ", ".join(parts) + ")" if parts else "()"
    return cls_name, method_name, args_repr


def trace_calls(log: logging.Logger, entry_level: int = logging.INFO) -> Callable[[F], F]:
    """
    Log ``class_name.method_name`` (or ``module.function``) and args on entry,
    run the callable inside try/except, and log full exception context on failure.
    """

    def decorator(fn: F) -> F:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            cls_name, method_name, args_repr = _call_context(fn, args, kwargs)
            log.log(
                entry_level,
                "%s.%s called | args: %s",
                cls_name,
                method_name,
                args_repr,
            )
            try:
                return fn(*args, **kwargs)
            except Exception as exc:
                log.exception(
                    "%s.%s failed | args: %s | error_type=%s | error=%s",
                    cls_name,
                    method_name,
                    args_repr,
                    type(exc).__name__,
                    exc,
                )
                raise

        return wrapper  # type: ignore[return-value]

    return decorator
