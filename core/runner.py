# -*- coding: utf-8 -*-
"""core/runner.py —— 跑批流程走一遍

外壳把顺序、报文形态、上送节奏都摆好，轨迹本身用一条演示用的椭圆环线，
不追求像真跑。真实轨迹生成是使用者的活。
"""
from __future__ import annotations

import math
import random
import threading
import time
from typing import Any

from . import endpoints as ep
from .models import FinishBody, LockedResult, RunLatLng
from .session import SESSION

EARTH_M = 111320.0          # 每度纬度对应的米数近似
LAP_M = 400.0               # 演示环线周长


def demo_track(center_lat: float, center_lng: float, laps: int = 3,
               pace_sec_per_km: int = 360, seed: int = 7) -> list[RunLatLng]:
    """生成演示环线。椭圆半轴按周长 400 m 反解，点间隔按配速换算。"""
    rnd = random.Random(seed)
    target_r = LAP_M / (2 * math.pi)
    a = 55.0                              # 半长轴（米）
    b = math.sqrt(max(2 * target_r ** 2 - a ** 2, 1.0))

    speed = 1000.0 / pace_sec_per_km       # m/s
    step_m = speed * 2.0                   # 每 2 秒一个点
    total_m = LAP_M * laps
    n = int(total_m / step_m)

    pts: list[RunLatLng] = []
    t0 = int(time.time())
    for i in range(n):
        s = i * step_m
        theta = (s / LAP_M) * 2 * math.pi
        x = a * math.cos(theta)
        y = b * math.sin(theta)
        # 加一点抖动，避免点严格落在同一条数学线上
        x += rnd.uniform(-1.2, 1.2)
        y += rnd.uniform(-1.2, 1.2)

        lat = center_lat + y / EARTH_M
        lng = center_lng + x / (EARTH_M * math.cos(math.radians(center_lat)))
        pts.append(RunLatLng(
            index=i, lat=round(lat, 8), lng=round(lng, 8),
            accuracy=round(rnd.uniform(3.0, 6.5), 1),
            collectTime=t0 + int(s / speed),
            createTime=t0 + int(s / speed),
            runTime=int(s),
            satellites=rnd.randint(8, 14),
            state=1,
            offFenceDisM=0.0,
        ))
    return pts


def _chunk(seq: list, size: int) -> list[list]:
    return [seq[i:i + size] for i in range(0, len(seq), size)]


def run_demo_job(gw, plan: dict[str, Any], *, center_lat: float = 30.86,
                 center_lng: float = 120.09, laps: int = 3,
                 pace_sec_per_km: int = 360) -> None:
    """按真实链路顺序把报文走一遍。

    demo 适配器下全部干跑，只落日志不出网。
    """
    code = f"DEMO{int(time.time())}"
    pts = demo_track(center_lat, center_lng, laps=laps, pace_sec_per_km=pace_sec_per_km)
    distance = int(len(pts) * (1000.0 / pace_sec_per_km) * 2.0)
    duration = int(distance / (1000.0 / pace_sec_per_km))
    steps_total: list[dict] = []
    pace_total: list[dict] = []

    steps = len(ep.UPLOAD_SEQUENCE) + 3
    SESSION.begin_job(steps, "演示跑批")
    try:
        # 1 起跑
        r = gw.call(ep.START_SUN_RUN, {
            "planId": plan.get("planId", ""),
            "distance": distance,
            "schoolId": SESSION.cfg.get("school_id", ""),
        }, run_code=code, action="start")
        SESSION.push_log("起跑", _brief(r))

        # 2~6 五类过程数据
        for path in ep.UPLOAD_SEQUENCE:
            if path == ep.UPLOAD_RUN_RECORD:
                for idx, part in enumerate(_chunk([p.to_dict() for p in pts], 40)):
                    rr = gw.call(path, {"runRecordCode": code, "pois": part, "seq": idx},
                                 run_code=code, action="upload")
                    SESSION.push_log(f"上送轨迹 {idx + 1}", _brief(rr))
            elif path == ep.UPLOAD_STEPS_RECORD:
                for idx, part in enumerate(_chunk(steps_total, 20) or [[]]):
                    rr = gw.call(path, {"runRecordCode": code, "stepList": part}, run_code=code, action="upload")
                    SESSION.push_log(f"上送步频 {idx + 1}", _brief(rr))
            elif path == ep.UPLOAD_PACE_RECORD:
                for idx, part in enumerate(_chunk(pace_total, 20) or [[]]):
                    rr = gw.call(path, {"runRecordCode": code, "paceList": part}, run_code=code, action="upload")
                    SESSION.push_log(f"上送配速 {idx + 1}", _brief(rr))
            else:
                rr = gw.call(path, {"runRecordCode": code}, run_code=code, action="upload")
                SESSION.push_log(path.split("/")[-1], _brief(rr))

        # 7 结束
        body = FinishBody(
            runRecordCode=code, duration=duration, distance=distance,
            totalStep=len(pts), pois=[p.to_dict() for p in pts],
            stepList=steps_total, paceList=pace_total,
            lockedResult=LockedResult(duration=duration, pace=pace_sec_per_km,
                                      distance=distance)
            if plan.get("lockedResultEnabled") else None,
        )
        rr = gw.call(ep.FINISH_SUN_RUN, body.to_dict(), run_code=code, action="finish")
        SESSION.push_log("结束", _brief(rr))
    finally:
        SESSION.end_job()


def _brief(r) -> str:
    if r.dry_run:
        return f"干跑 ok · sign={r.request_headers.get('sign', '')[:20]}… · body={len(r.request_body)}B"
    return f"{'ok' if r.ok else 'fail'} · http={r.status} · code={r.code} · {r.msg}"


def start_background(gw, plan: dict[str, Any]) -> threading.Thread:
    t = threading.Thread(target=run_demo_job, args=(gw, plan), daemon=True)
    t.start()
    return t
