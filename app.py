# -*- coding: utf-8 -*-
"""app.py —— 闪动校园外壳入口

起一个本地 Flask 服务，页面在 ui/ 下，纯 HTML/CSS/JS，不依赖任何前端框架。
签名与出网能力由 adapters 提供，外壳本身不含签名实现。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import socket
import threading
import time
import webbrowser

from flask import Flask, jsonify, request, send_from_directory

from core import endpoints as ep
from core.gateway import Gateway
from core.runner import start_background
from core.session import SESSION

ROOT = pathlib.Path(__file__).resolve().parent
UI_DIR = ROOT / "ui"
LOG_DIR = ROOT / "logs"

app = Flask(__name__, static_folder=None)


# ---------------------------------------------------------------- 页面
@app.get("/")
def index():
    return send_from_directory(UI_DIR, "index.html")


@app.get("/ui/<path:name>")
def ui_asset(name: str):
    return send_from_directory(UI_DIR, name)


@app.get("/favicon.ico")
def favicon():
    return ("", 204)


# ---------------------------------------------------------------- 状态
@app.get("/api/state")
def api_state():
    snap = SESSION.snapshot()
    snap["adapters"] = SESSION.adapter_list()
    snap["endpoints"] = ep.MAIN_FLOW
    snap["upload_sequence"] = ep.UPLOAD_SEQUENCE
    snap["version"] = "0.1.0"
    return jsonify(snap)


@app.post("/api/config")
def api_config():
    patch = request.get_json(silent=True) or {}
    cfg = SESSION.apply(patch)
    return jsonify({"ok": True, "cfg": cfg})


# ---------------------------------------------------------------- 单接口试打
@app.post("/api/action")
def api_action():
    data = request.get_json(silent=True) or {}
    path = (data.get("path") or "").strip()
    if not path:
        return jsonify({"ok": False, "msg": "没填接口路径"}), 400
    body = data.get("body") or {}
    if isinstance(body, str):
        try:
            body = json.loads(body) if body.strip() else {}
        except json.JSONDecodeError as exc:
            return jsonify({"ok": False, "msg": f"报文体不是合法 JSON：{exc}"}), 400
    gw: Gateway = SESSION.gateway()
    result = gw.call(path, body, run_code=data.get("run_code") or "",
                     action=data.get("action") or "")
    return jsonify(result.to_dict())


# ---------------------------------------------------------------- 跑批
@app.post("/api/job/start")
def api_job_start():
    if SESSION.job.get("running"):
        return jsonify({"ok": False, "msg": "上一轮还在跑"}), 409
    data = request.get_json(silent=True) or {}
    plan = {
        "planId": data.get("planId") or "",
        "lockedResultEnabled": bool(data.get("lockedResultEnabled")),
    }
    start_background(SESSION.gateway(), plan)
    return jsonify({"ok": True, "msg": "已开始"})


@app.get("/api/job")
def api_job():
    return jsonify(SESSION.job)


# ---------------------------------------------------------------- 报文日志
@app.get("/api/log")
def api_log():
    limit = min(int(request.args.get("limit", 20)), 200)
    path = LOG_DIR / "gateway.jsonl"
    if not path.exists():
        return jsonify({"ok": True, "items": []})
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()[-limit:]
    items = []
    for line in lines:
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return jsonify({"ok": True, "items": items[::-1]})


@app.post("/api/log/clear")
def api_log_clear():
    path = LOG_DIR / "gateway.jsonl"
    if path.exists():
        path.write_text("", encoding="utf-8")
    return jsonify({"ok": True})


# ---------------------------------------------------------------- 启动
def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description="闪动校园外壳")
    parser.add_argument("--port", type=int, default=0, help="0 表示随机可用端口")
    parser.add_argument("--no-browser", action="store_true", help="只起服务不开浏览器")
    args = parser.parse_args()

    port = args.port or _free_port()
    url = f"http://127.0.0.1:{port}/"
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    print(f"[shell] {url}")
    print(f"[shell] 适配器：{', '.join(a['name'] for a in SESSION.adapter_list())}")
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False, threaded=True)


if __name__ == "__main__":
    main()
