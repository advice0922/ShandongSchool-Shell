# -*- coding: utf-8 -*-
"""adapters/template_adapter.py —— 接 native 签名的模板

这个文件默认不导入、不注册，改完之后在 core/adapter.py 的 BUILTIN_MODULES
里加上 "adapters.template_adapter"，配置页就会出现 native 选项。

思路：签名在 liby.so 里，Java 层只是把 JSON 交给 native 入口。
所以外壳这一侧只要能调到同一个入口，签名就一致。
两条路：
    A. 用 ctypes 直接加载那个 .so（只有 Linux/Android 能加 .so，Windows 上加不了）；
    B. 起一个 Java 小进程（JNI）或带同样库的容器，外壳通过本地端口问它要签名。
B 更通用，A 只在 Linux 宿主机上成立。

下面两段都是骨架：导出符号名、参数类型、返回值编码都标了待确认，
不要当成已经验证过的东西直接用。
"""
from __future__ import annotations

import os
import subprocess
from typing import Any

from core.adapter import AdapterError, SignAdapter

# --------------------------------------------------------------------------
# 路线 A：ctypes 直接吃 .so（仅 Linux 宿主机可加载）
# --------------------------------------------------------------------------
LIB_PATH = os.environ.get("SDL_LIBY_PATH", "")          # 例：/opt/liby.so
JNI_SYMBOL = "Java_com_huachenjie_a_A_sr"                # 待确认导出名
FIXED_TOKEN_GETTER = "Java_com_huachenjie_b_e_b"         # e.b() 的固定串，待确认


def _bind_liby(path: str):
    import ctypes

    lib = ctypes.CDLL(path)
    # 参数按 Java 的 JNI 签名推：(JNIEnv*, jobject, jstring json, jstring fixed) -> jstring
    # 实际是不是这个形态要拿 readelf -s 看导出表确认
    fn = getattr(lib, JNI_SYMBOL)
    fn.restype = ctypes.c_void_p
    fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
    return lib, fn


# --------------------------------------------------------------------------
# 路线 B：签名服务（外壳通过 HTTP 问本地守护要值）
# --------------------------------------------------------------------------
SIGNER_URL = os.environ.get("SDL_SIGNER_URL", "")        # 例：http://127.0.0.1:18080/sign


class NativeAdapter(SignAdapter):
    name = "native"
    description = "接 native liby.so 的签名（ctypes 或本地签名服务），需自行填路径"
    demo_only = False

    def __init__(self, mode: str = "http", **_: Any):
        self.mode = mode
        self.lib = None
        self.fn = None
        if mode == "ctypes":
            if not LIB_PATH:
                raise AdapterError("没设 SDL_LIBY_PATH")
            self.lib, self.fn = _bind_liby(LIB_PATH)

    def sign(self, body_json: str, *, path: str) -> str:
        if self.mode == "ctypes":
            # JNIEnv 与 jobject 在纯 native 调用里没有真实值，这条路要先确认
            # 导出函数是不是带 JNIEnv 参数；如果不带，去掉前两个参数即可
            raw = self.fn(None, None, body_json.encode("utf-8"), b"")
            if not raw:
                raise AdapterError("native 返回空")
            return raw.decode("utf-8", "replace")

        if not SIGNER_URL:
            raise AdapterError("没设 SDL_SIGNER_URL")
        import json
        import urllib.request

        req = urllib.request.Request(
            SIGNER_URL,
            data=json.dumps({"path": path, "body": body_json}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        sign = data.get("sign")
        if not sign:
            raise AdapterError(f"签名服务没返回 sign：{data}")
        return sign

    def ext(self, *, run_code: str, action: str, timestamp: int) -> dict | None:
        if not run_code:
            return None
        # 风控 ext 由 native N.f(timestamp, action, runCode) 生成，
        # 同样是待确认入口；这里先给出形态，不要当成可用实现
        return None


def start_helper(cmd: list[str]) -> subprocess.Popen:
    """起一个签名助手进程（容器或 jni 宿主），外壳退出时记得收回。"""
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


# 确认可用之后再打开这一行，配置页就能选到 native
# register(NativeAdapter)
