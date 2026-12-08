"""Consistent API envelope.

Success:  {"ok": true,  "data": ...}
Failure:  {"ok": false, "error": {"code": "...", "message": "...", "details": [{"field": ..., "message": ...}]}}
"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Envelope(BaseModel, Generic[T]):
    ok: bool = True
    data: T


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


def error_body(code: str, message: str, details: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message, "details": details or []}}
