#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W5 核心：工具集 + Function Schema
================================================
FDE 认知：AI 要接进客户真实业务，光会聊天没用，必须能调用客户的系统。
Function Calling 就是 LLM 和系统之间的"协议"——
LLM 说"我要查订单，参数是 C001"，系统执行后把结果还给 LLM。

本模块提供三个工具（对应 FDE 现场最常见的三类系统）：
 1. query_order     —— 查订单（连 W1/W2 的清洗数据，模拟 ERP/订单系统）
 2. query_logistics —— 查物流（模拟第三方物流 API）
 3. search_sop      —— 查知识库（复用 W3 切分 + W4 的 LSA 语义检索）

每个工具都配一份标准 JSON Schema（OpenAI function calling 格式），
这样换成真实 LLM 时，把 TOOL_SCHEMAS 直接塞进 API 请求即可，Agent 代码不用改。

关键设计：工具失败时返回 {"success": False, ...}，而不是抛异常或编造数据。
——FDE 现场铁律：查不到就说查不到，绝不能让 AI 瞎编一个订单号。
"""
import csv
import json
import sys
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

BASE = Path(__file__).parent.parent          # W5/
DATA = BASE / "data"
W4_SCRIPTS = BASE.parent / "W4" / "scripts"
W3_CHUNKS = BASE.parent / "W3" / "output" / "chunks"

ORDERS_CSV = DATA / "clean_orders.csv"
LOGISTICS_JSON = DATA / "logistics.json"


# ============================================================
# 工具 1：查订单
# ============================================================
def query_order(customer_id: str) -> dict:
    """按客户 ID 查订单：返回订单数、总消费、最近订单。"""
    if not ORDERS_CSV.exists():
        return {"success": False, "error": "订单数据文件不存在"}

    with open(ORDERS_CSV, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    orders = [r for r in rows if r["customer_id"].upper() == customer_id.upper()]
    if not orders:
        # 查不到就如实返回，让 Agent 走降级话术，而不是编一个订单出来
        return {
            "success": False,
            "error": f"未找到客户 {customer_id} 的订单",
            "hint": "请确认客户编号格式（如 C001），或转人工客服",
        }

    amounts = [float(r["amount"]) for r in orders]
    orders.sort(key=lambda r: r["order_date"], reverse=True)
    return {
        "success": True,
        "customer_id": customer_id,
        "customer_name": orders[0]["customer_name"],
        "order_count": len(orders),
        "total_amount": round(sum(amounts), 2),
        "average_amount": round(sum(amounts) / len(amounts), 2),
        "recent_orders": [
            {"order_id": r["order_id"], "date": r["order_date"],
             "amount": float(r["amount"]), "status": r["status"]}
            for r in orders[:3]
        ],
    }


# ============================================================
# 工具 2：查物流
# ============================================================
def _ensure_logistics_data():
    """首次运行时从订单数据生成模拟物流表（让项目自包含）。"""
    if LOGISTICS_JSON.exists():
        return
    with open(ORDERS_CSV, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    statuses = ["已签收", "运输中", "派送中", "已签收", "运输中", "异常-地址不详"]
    tracks = {}
    for i, r in enumerate(rows):  # 覆盖全部订单，保证链式调用能拿到物流
        tracks[r["order_id"]] = {
            "order_id": r["order_id"],
            "status": statuses[i % len(statuses)],
            "carrier": ["顺丰", "中通", "京东物流"][i % 3],
            "last_update": r["order_date"],
            "location": ["杭州转运中心", "上海分拨中心", "宁波配送站"][i % 3],
        }
    LOGISTICS_JSON.write_text(
        json.dumps(tracks, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def query_logistics(order_id: str) -> dict:
    """按订单号查物流状态。"""
    _ensure_logistics_data()
    tracks = json.loads(LOGISTICS_JSON.read_text(encoding="utf-8"))
    key = order_id.upper()
    if key not in tracks:
        return {
            "success": False,
            "error": f"未查到订单 {order_id} 的物流信息",
            "hint": "请确认订单号（格式如 O10019），或联系物流客服",
        }
    return {"success": True, **tracks[key]}


# ============================================================
# 工具 3：查 SOP 知识库（复用 W3 切分 + W4 语义检索）
# ============================================================
_sop_retriever = None


def _get_sop_retriever():
    """懒加载检索器：只在第一次调用时训练 LSA 模型，避免重复开销。"""
    global _sop_retriever
    if _sop_retriever is None:
        if not W4_SCRIPTS.exists() or not W3_CHUNKS.exists():
            return None
        sys.path.insert(0, str(W4_SCRIPTS))
        from embedding import build_lsa_model
        from retriever import VectorRetriever, load_chunks

        chunks = load_chunks(W3_CHUNKS)
        if not chunks:
            return None
        # 训练时会打印词表信息，重定向掉保持 Agent 日志干净
        with redirect_stdout(StringIO()):
            model = build_lsa_model([c["text"] for c in chunks], dim=20)
            _sop_retriever = VectorRetriever(model, chunks)
    return _sop_retriever


def search_sop(question: str, top_k: int = 1) -> dict:
    """用语义检索查电商 SOP：返回最相关知识块 + 来源（可溯源）。"""
    retriever = _get_sop_retriever()
    if retriever is None:
        return {"success": False, "error": "知识库不可用（W3/W4 数据缺失）"}
    results = retriever.search(question, top_k=top_k)
    if not results:
        return {"success": False, "error": "知识库中没有相关内容"}
    return {
        "success": True,
        "answers": [
            {
                "text": r.text,
                "source": r.source,
                "heading": r.heading,
                "score": round(r.score, 3),
            }
            for r in results
        ],
    }


# ============================================================
# 工具注册表 + Function Schema（OpenAI 兼容格式）
# ============================================================
TOOL_REGISTRY = {
    "query_order": query_order,
    "query_logistics": query_logistics,
    "search_sop": search_sop,
}

# 这段结构直接可以放进 OpenAI/DeepSeek/通义 的 tools 参数里
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "query_order",
            "description": "查询客户的订单信息。当用户询问某客户的订单数、消费金额、买了什么、订单状态时调用。客户编号格式如 C001。",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "客户编号，如 C001"}
                },
                "required": ["customer_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_logistics",
            "description": "查询订单的物流状态。当用户询问订单到哪了、发货没有、快递状态、物流公司时调用。订单号格式如 O10019。",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "订单号，如 O10019"}
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_sop",
            "description": "搜索电商售后/活动/客服 SOP 知识库。当用户询问退货政策、退款时效、运费承担、优惠活动规则等业务流程问题时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "用户的问题原文"}
                },
                "required": ["question"],
            },
        },
    },
]


def execute_tool(name: str, arguments: dict) -> dict:
    """统一执行入口：Agent 只认这个接口，不关心工具内部实现。"""
    func = TOOL_REGISTRY.get(name)
    if func is None:
        return {"success": False, "error": f"未知工具: {name}"}
    try:
        return func(**arguments)
    except TypeError as e:
        return {"success": False, "error": f"参数错误: {e}"}
    except Exception as e:
        return {"success": False, "error": f"工具执行异常: {type(e).__name__}: {e}"}


if __name__ == "__main__":
    print("=== 工具集自检 ===\n")
    for name, args in [
        ("query_order", {"customer_id": "C001"}),
        ("query_order", {"customer_id": "C999"}),
        ("query_logistics", {"order_id": "O10019"}),
        ("query_logistics", {"order_id": "O99999"}),
        ("search_sop", {"question": "退货运费谁承担"}),
    ]:
        result = execute_tool(name, args)
        status = "OK " if result["success"] else "FAIL"
        preview = json.dumps(result, ensure_ascii=False)[:110]
        print(f"[{status}] {name}({args}) -> {preview}")
    print(f"\nFunction Schema 数量: {len(TOOL_SCHEMAS)}")
