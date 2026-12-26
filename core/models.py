# -*- coding: utf-8 -*-
"""core/models.py —— 协议数据模型

字段名与线上 JSON 保持一致（驼峰），不改成 snake_case，
这样 to_dict() 出来的东西可以直接当报文体用。
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class RunLatLng:
    """轨迹点。字段顺序即 JSON 顺序，签名按这个顺序序列化。"""

    index: int = 0
    lat: float = 0.0
    lng: float = 0.0
    accuracy: float = 0.0
    collectTime: int = 0
    createTime: int = 0
    runTime: int = 0
    satellites: int = 0
    state: int = 0
    offFenceDisM: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LockedResult:
    """锁定成绩。计划开 lockedResultEnabled 时才写进 finish 报文。"""

    duration: int = 0
    pace: int = 0
    distance: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SchoolRule:
    """学校规则。face 三字段是 8.8.8 新增。"""

    faceOpenFlag: bool = False
    faceRequiredTimes: int = 0
    faceRequiredSuccessTimes: int = 0
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class RunPlan:
    """跑步计划。lockedResultEnabled 决定结束时要不要带 lockedResult。"""

    planId: str = ""
    name: str = ""
    distance: int = 0
    lockedResultEnabled: bool = False
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class FinishBody:
    """finish 报文体。lockedResult 为空时整个字段不写，不要留 null。"""

    runRecordCode: str = ""
    duration: int = 0
    distance: int = 0
    totalStep: int = 0
    stepInterval: list = field(default_factory=list)
    paceInterval: list = field(default_factory=list)
    targetPoints: dict = field(default_factory=dict)
    alignType: int = 0
    pauseCount: int = 0
    pauseTimes: list = field(default_factory=list)
    cheatList: list = field(default_factory=list)
    status: int = 0
    invalidReasons: list = field(default_factory=list)
    faceCheckRecordList: list = field(default_factory=list)
    abnormalCodes: list = field(default_factory=list)
    pois: list = field(default_factory=list)
    stepList: list = field(default_factory=list)
    paceList: list = field(default_factory=list)
    lockedResult: LockedResult | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if self.lockedResult is None:
            # 未启用锁定成绩时不写字段，避免服务端按"空成绩"处理
            d.pop("lockedResult", None)
        return d


@dataclass
class RunRecord:
    """记录页用的展示对象，字段来自 pageSunRunRecord 的响应对应项。"""

    runRecordCode: str = ""
    distance: float = 0.0
    duration: int = 0
    pace: float = 0.0
    startTime: str = ""
    status: int = 0
    raw: dict[str, Any] = field(default_factory=dict)
