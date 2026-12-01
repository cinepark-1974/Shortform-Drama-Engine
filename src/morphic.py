"""Morphic Direct API (https://morphic.com/docs/api) — 연결 시험 단계.
Base URL: https://mcp.morphic.com/v1/direct · Authorization: Bearer <MORPHIC_API_KEY>
도구 호출: POST /tools/{tool_name}  body {"input": {...}} · 생성 추적: GET /generations/{id}?wait=초
실제 응답 모양은 시험 결과를 보고 확정한다 (추측으로 영상 모듈을 만들지 않음)."""
from __future__ import annotations

import json

import requests

BASE = "https://mcp.morphic.com/v1/direct"


def _h(key: str) -> dict:
    return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def call(key: str, tool: str, inp: dict | None = None, timeout: int = 60) -> tuple[int, dict | str]:
    r = requests.post(f"{BASE}/tools/{tool}", headers=_h(key), data=json.dumps({"input": inp or {}}), timeout=timeout)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text[:2000]


def catalog(key: str, timeout: int = 60) -> tuple[int, dict | str]:
    r = requests.get(f"{BASE}/tools", headers=_h(key), timeout=timeout)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text[:2000]


def generation(key: str, gid: str, wait: int = 0, timeout: int = 90) -> tuple[int, dict | str]:
    r = requests.get(f"{BASE}/generations/{gid}", headers=_h(key), params={"wait": wait} if wait else None, timeout=timeout)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text[:2000]
