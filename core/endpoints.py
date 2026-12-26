# -*- coding: utf-8 -*-
"""core/endpoints.py —— 协议端点常量

路径取自 8.8.1 / 8.8.8 两版 dex 的 run-front 路径集合，两版完全一致。
所有路径都拼在 base_url 之后，base_url 由使用者在配置页填。
"""
from __future__ import annotations

BASE_PREFIX = "run-front"

# ---------------------------------------------------------------- 登录与账号
LOGIN_V3 = "account/login_v3"
GET_AUTH_CODE = "account/getAuthCode"
QUERY_COMMON_USER_INFO = "account/queryCommonUserInfo"
LOGIN_CHECK = "auth/loginCheck"
LOGIN_PASSWORD = "auth/loginPassword"
GET_USER_FACE_IMG = "face/getUserFaceImg"

# ---------------------------------------------------------------- 公共配置
COMMON_UPDATE = "common/update"
GET_CONFIG = "common/getConfig"
SCHOOL_DETAILS = "api/school/details"
OSS_TOKEN = "aliyun/oss/getToken"

# ---------------------------------------------------------------- 跑步主流程
PLAN_SELECT_LIST = "run/plan/selectList"
CHECK_SUN_RUN_CONFIG = "run/checkSunRunConfig"
START_SUN_RUN = "run/startSunRun_v2"
FINISH_SUN_RUN = "run/finishSunRun_v2"
ABNORMAL_FINISH = "run/abnormalFinishSunRun"
QUERY_UNFINISH_RUN = "run/queryUnFinishRun"
QUERY_RECORD_COUNT = "run/queryRunRecordCount"

# ---------------------------------------------------------------- 过程上送
UPLOAD_RUN_RECORD = "run/uploadRunRecord"
UPLOAD_STEPS_RECORD = "run/uploadStepsRecord"
UPLOAD_PACE_RECORD = "run/uploadPaceRecord"
UPLOAD_STRIDE_RECORD = "run/uploadStrideRecord"
UPLOAD_PASS_POINT = "run/uploadPassPoint"

# ---------------------------------------------------------------- 围栏
FILTER_USABLE_FENCE = "school/filterUsableFence"
QUERY_SCHOOL_FENCES = "school/querySchoolFences"

# ---------------------------------------------------------------- 记录查询
RUN_RECORD_DETAIL = "run/runRecordDetail"
QUERY_ABSTRACT_INFO = "run/querySunRunAbstractInfoV2"
PAGE_SUN_RUN_RECORD = "run/pageSunRunRecord"

# ---------------------------------------------------------------- 自由跑链路
START_FREE_RUN = "run/startFreeRun"
FINISH_FREE_RUN = "run/finishFreeRun"
NFC_VERIFY_STATUS = "nfc/verification-status"

# ---------------------------------------------------------------- 8.8.8 新增
QUERY_SUN_RUN_RECORD_DETAIL = "run/querySunRunRecordDetail"
RUN_RECORD_TRACK = "run/runRecordTrack"
ACTIVITY_RUN_RECORD_DETAIL = "school-activities/run-records/detail"
ACTIVITY_RUN_RECORD_TRACK = "school-activities/run-records/track"
ACTIVITY_RUN_RECORD_PAGE = "school-activities/run-records/page"


# 跑步主链路 27 条，按业务阶段分组，界面上的流程条直接吃这张表
MAIN_FLOW = {
    "配置": [GET_CONFIG, SCHOOL_DETAILS],
    "登录": [LOGIN_V3, LOGIN_CHECK],
    "计划": [PLAN_SELECT_LIST, CHECK_SUN_RUN_CONFIG],
    "起跑": [START_SUN_RUN, QUERY_UNFINISH_RUN],
    "上送": [UPLOAD_PASS_POINT, UPLOAD_RUN_RECORD, UPLOAD_STEPS_RECORD,
             UPLOAD_PACE_RECORD, UPLOAD_STRIDE_RECORD],
    "结束": [FINISH_SUN_RUN, ABNORMAL_FINISH, QUERY_RECORD_COUNT],
    "查询": [PAGE_SUN_RUN_RECORD, RUN_RECORD_DETAIL, QUERY_ABSTRACT_INFO],
    "围栏": [QUERY_SCHOOL_FENCES, FILTER_USABLE_FENCE],
}

# 起跑之后按顺序上送的五类过程数据，外壳的模拟跑批按这个顺序走
UPLOAD_SEQUENCE = [
    UPLOAD_PASS_POINT,
    UPLOAD_RUN_RECORD,
    UPLOAD_STEPS_RECORD,
    UPLOAD_PACE_RECORD,
    UPLOAD_STRIDE_RECORD,
]


def full_path(path: str, base_url: str = "") -> str:
    """拼出完整 URL。base_url 已带 run-front 前缀时不再重复拼。"""
    base = base_url.rstrip("/")
    if base.endswith(BASE_PREFIX):
        return f"{base}/{path}"
    return f"{base}/{BASE_PREFIX}/{path}"
