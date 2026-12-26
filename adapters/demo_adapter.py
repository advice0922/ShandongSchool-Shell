# -*- coding: utf-8 -*-
"""adapters/demo_adapter.py —— 演示适配器

签名值是一段假串，只够跑通界面与报文构造，拿去打真实服务端一定被拒。
网关认出 demo_only 之后不出网，所以接了它也不会误发请求。
"""
from __future__ import annotations

import hashlib

from core.adapter import SignAdapter, register


@register
class DemoAdapter(SignAdapter):
    name = "demo"
    description = "演示用：签名给假值，网关不出网，只把构造好的报文吐出来"
    demo_only = True

    def sign(self, body_json: str, *, path: str) -> str:
        digest = hashlib.sha1(f"{path}|{body_json}".encode("utf-8")).hexdigest()
        return f"DEMO-{digest[:16].upper()}"

    def ext(self, *, run_code: str, action: str, timestamp: int) -> dict | None:
        # 演示实现只证明"有 run_code 才带 ext"这条规则，值本身无意义
        if not run_code:
            return None
        digest = hashlib.md5(f"{run_code}|{action}|{timestamp}".encode()).hexdigest()
        return {"t": timestamp, "a": action, "v": digest[:12]}
