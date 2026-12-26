# -*- coding: utf-8 -*-
"""core/adapter.py —— 签名适配器注册点

整个外壳只有这里留空。界面、路由、报文构造、上送顺序、错误分类全部给足，
签名值由使用者自己接进来：拿 native 库算、接自建服务端算、或者用已授权的
第三方签名服务，都往 SignAdapter 上挂。

约定：
    1. 适配器只负责"算签名"和"补 ext"，不负责发请求；
    2. demo_only = True 的适配器不允许真发请求，网关会走干跑模式；
    3. sign() 的入参是已经序列化好的报文体字符串，不是 dict。
"""
from __future__ import annotations

import importlib
from abc import ABC, abstractmethod
from typing import Any


class AdapterError(Exception):
    """适配器层错误：没注册、签名失败、ext 生成失败。"""


class SignAdapter(ABC):
    #: 注册名，配置页下拉框显示这个
    name: str = "unnamed"
    #: 给人看的一句话说明
    description: str = ""
    #: True 表示只用于演示，网关不出网
    demo_only: bool = True

    @abstractmethod
    def sign(self, body_json: str, *, path: str) -> str:
        """算出签名值。

        body_json 是报文体序列化后的字符串，path 是接口路径（便于按接口选算法）。
        返回值直接写进请求头。
        """
        raise NotImplementedError

    def ext(self, *, run_code: str, action: str, timestamp: int) -> dict[str, Any] | None:
        """生成风控字段 ext。

        默认返回 None，表示不带。真实实现按 runRecordCode 派生，
        没有 runRecordCode 的请求应该返回 None，让网关把字段摘掉。
        """
        return None


_REGISTRY: dict[str, type[SignAdapter]] = {}
BUILTIN_MODULES = ("adapters.demo_adapter",)


def register(cls: type[SignAdapter]) -> type[SignAdapter]:
    if not getattr(cls, "name", None) or cls.name == "unnamed":
        raise AdapterError(f"{cls.__name__} 没有设置 name")
    _REGISTRY[cls.name] = cls
    return cls


def _load_builtin() -> None:
    for mod in BUILTIN_MODULES:
        try:
            importlib.import_module(mod)
        except ImportError:
            continue


def available() -> list[dict[str, Any]]:
    """列出可用适配器，供界面下拉框。"""
    _load_builtin()
    return [{"name": c.name, "description": c.description, "demo_only": c.demo_only}
            for c in _REGISTRY.values()]


def load(name: str, **cfg: Any) -> SignAdapter:
    _load_builtin()
    cls = _REGISTRY.get(name)
    if cls is None:
        raise AdapterError(
            f"没有名为 {name!r} 的适配器。已注册：{sorted(_REGISTRY) or '空'}。"
            "在 adapters/ 下新建一个并调用 core.adapter.register 即可"
        )
    try:
        return cls(**cfg)
    except TypeError as exc:
        raise AdapterError(f"适配器 {name} 初始化失败：{exc}") from exc
