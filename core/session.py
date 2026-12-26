# -*- coding: utf-8 -*-
"""core/session.py —— 运行期状态

只管三件事：当前配置、当前网关、跑批进度。不落盘，重启即清。
"""
from __future__ import annotations

import threading
import time
from typing import Any

from .adapter import AdapterError, SignAdapter, available, load
from .gateway import Constants, Gateway

DEFAULT_CFG: dict[str, Any] = {
    "base_url": "",
    "adapter": "demo",
    "token": "",
    "app_version": "8.8.8",
    "build_version": "26122510",
    "app_code": "SD001",
    "field_seed": "F44B0282BEA83557",
    "h": "huachenjie",
    "school_id": "",
    "student_no": "",
}


class Session:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.cfg: dict[str, Any] = dict(DEFAULT_CFG)
        self._gw: Gateway | None = None
        self.job: dict[str, Any] = {"running": False, "step": 0, "total": 0,
                                    "label": "", "logs": [], "started": 0.0}

    # ---------------------------------------------------------------- 配置
    def apply(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            for key, val in patch.items():
                if key in self.cfg and val is not None:
                    self.cfg[key] = val
            self._gw = None
            return dict(self.cfg)

    def adapter_list(self) -> list[dict[str, Any]]:
        return available()

    def gateway(self) -> Gateway:
        with self._lock:
            if self._gw is not None:
                return self._gw
            try:
                adapter: SignAdapter = load(self.cfg["adapter"])
            except AdapterError:
                adapter = load("demo")
            consts = Constants(
                app_version=self.cfg["app_version"],
                build_version=self.cfg["build_version"],
                app_code=self.cfg["app_code"],
                field_seed=self.cfg["field_seed"],
                h=self.cfg["h"],
            )
            self._gw = Gateway(self.cfg["base_url"], adapter, consts,
                               token=self.cfg["token"])
            return self._gw

    # ---------------------------------------------------------------- 跑批状态
    def begin_job(self, total: int, label: str) -> None:
        with self._lock:
            self.job = {"running": True, "step": 0, "total": total,
                        "label": label, "logs": [], "started": time.time()}

    def push_log(self, step: str, detail: str) -> None:
        with self._lock:
            self.job["step"] = len(self.job["logs"]) + 1
            self.job["logs"].append({"t": time.strftime("%H:%M:%S"),
                                     "step": step, "detail": detail})

    def end_job(self) -> None:
        with self._lock:
            self.job["running"] = False

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "cfg": dict(self.cfg),
                "has_gateway": self._gw is not None,
                "adapter": self._gw.adapter.name if self._gw else self.cfg["adapter"],
                "job": dict(self.job),
            }


SESSION = Session()
