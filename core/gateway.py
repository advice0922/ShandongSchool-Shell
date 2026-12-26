# -*- coding: utf-8 -*-
"""core/gateway.py —— 请求管线

负责：序列化报文体 → 交给适配器算签名 → 拼公共头 → 出网 → 校验响应 code。
适配器交的是 demo 时走干跑模式：只把构造好的完整报文交回来，不出网。
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import requests

from .adapter import AdapterError, SignAdapter
from .endpoints import full_path

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"


@dataclass
class Constants:
    """公共参数常量。默认值取 8.8.8，改版本时整组一起换。"""

    app_version: str = "8.8.8"
    build_version: str = "26122510"
    app_code: str = "SD001"
    field_seed: str = "F44B0282BEA83557"
    h: str = "huachenjie"


@dataclass
class Result:
    ok: bool
    path: str
    url: str
    dry_run: bool = False
    status: int = 0
    code: Any = None
    msg: str = ""
    body: dict[str, Any] | None = None
    request_headers: dict[str, str] = field(default_factory=dict)
    request_body: str = ""
    elapsed_ms: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "path": self.path,
            "url": self.url,
            "dry_run": self.dry_run,
            "status": self.status,
            "code": self.code,
            "msg": self.msg,
            "body": self.body,
            "request_headers": self.request_headers,
            "request_body": self.request_body,
            "elapsed_ms": self.elapsed_ms,
        }


class Gateway:
    def __init__(self, base_url: str, adapter: SignAdapter,
                 consts: Constants | None = None, token: str = "",
                 timeout: int = 15):
        self.base_url = base_url or ""
        self.adapter = adapter
        self.consts = consts or Constants()
        self.token = token
        self.timeout = timeout
        self._lock = threading.Lock()
        LOG_DIR.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------- 序列化
    @staticmethod
    def dumps(body: dict[str, Any]) -> str:
        """报文体序列化。

        这里用紧凑分隔符、不转 ASCII，对齐 Fastjson 的默认输出。
        如果实际签名用的序列化参数不同（比如带空格、或转义中文），
        改这一个方法即可，签名输入会跟着变。
        """
        return json.dumps(body, ensure_ascii=False, separators=(",", ":"))

    # ---------------------------------------------------------------- 构造头
    def build_headers(self, body_json: str, path: str) -> dict[str, str]:
        c = self.consts
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "appVersion": c.app_version,
            "buildVersion": c.build_version,
            "appCode": c.app_code,
            "fieldSeed": c.field_seed,
            "h": c.h,
        }
        if self.token:
            headers["token"] = self.token
        headers["sign"] = self.adapter.sign(body_json, path=path)
        return headers

    # ---------------------------------------------------------------- 出网
    def call(self, path: str, body: dict[str, Any] | None = None,
             *, run_code: str = "", action: str = "") -> Result:
        body = body or {}
        if run_code:
            ext = self.adapter.ext(run_code=run_code, action=action or path,
                                   timestamp=int(time.time() * 1000))
            if ext:
                body["ext"] = ext
        body_json = self.dumps(body)
        url = full_path(path, self.base_url)

        try:
            headers = self.build_headers(body_json, path)
        except AdapterError as exc:
            return Result(False, path, url, msg=f"签名失败：{exc}", request_body=body_json)

        if self.adapter.demo_only:
            self._log(path, url, headers, body_json, None, dry=True)
            return Result(True, path, url, dry_run=True, status=0, code="DRY_RUN",
                          msg="演示适配器：报文已构造，未出网",
                          request_headers=headers, request_body=body_json)

        if not self.base_url:
            return Result(False, path, url, msg="没有填 base_url")

        t0 = time.time()
        for attempt in range(2):
            try:
                resp = requests.post(url, data=body_json.encode("utf-8"),
                                     headers=headers, timeout=self.timeout)
                break
            except requests.RequestException as exc:
                if attempt == 1:
                    return Result(False, path, url, msg=f"网络错误：{exc}",
                                  request_body=body_json)
                time.sleep(1.5)

        elapsed = int((time.time() - t0) * 1000)
        self._log(path, url, headers, body_json, resp.text, dry=False)

        try:
            payload = resp.json()
        except ValueError:
            return Result(False, path, url, status=resp.status_code,
                          msg=f"响应不是 JSON：{resp.text[:200]}",
                          request_headers=headers, request_body=body_json,
                          elapsed_ms=elapsed)

        code = payload.get("code")
        ok = resp.status_code == 200 and code in (0, "0", None, "SUCCESS")
        return Result(
            ok=ok, path=path, url=url, status=resp.status_code, code=code,
            msg=str(payload.get("msg") or payload.get("message") or ""),
            body=payload, request_headers=headers, request_body=body_json,
            elapsed_ms=elapsed,
        )

    # ---------------------------------------------------------------- 日志
    def _log(self, path: str, url: str, headers: dict[str, str],
             body_json: str, resp_text: str | None, *, dry: bool) -> None:
        """落一份报文日志。外壳最值钱的就是这个：签名输入一眼能看到。"""
        rec = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "path": path,
            "url": url,
            "dry_run": dry,
            "sign_input": body_json,
            "headers": {k: v for k, v in headers.items() if k != "token"},
            "response": (resp_text or "")[:2000],
        }
        line = json.dumps(rec, ensure_ascii=False)
        with self._lock:
            with open(LOG_DIR / "gateway.jsonl", "a", encoding="utf-8") as f:
                f.write(line + "\n")
