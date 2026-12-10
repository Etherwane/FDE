#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W5 接口层：如何把 Mock LLM 换成真实 LLM
================================================
核心设计：Agent 不关心决策来自谁，只认这个协议：
    decide(query, history) -> {"thought":..., "tool_calls":[...], "final_answer":...}

所以换真实 LLM 只需实现同样接口的决策器，agent.py 一行都不用改。
这就是"面向接口编程"在 AI 系统里的实际价值——FDE 现场经常要
把客户指定的模型（通义/DeepSeek/OpenAI）换进来，解耦让这件事变成 10 行代码。

本文件提供两个实现：
 1. MockFunctionCallingLLM —— 已实现（mock_llm.py），零依赖
 2. OpenAICompatibleLLM    —— 真实 LLM 接口骨架（需 openai 库 + API key）

为什么不直接跑真 LLM？
 - 本机无 openai 库、无 API key、网速慢（20-30KB/s）
 - 但接口和调用流程写完整，你在有 key 的环境填 3 个参数就能用
"""
from typing import Optional

from tools import TOOL_SCHEMAS


class OpenAICompatibleLLM:
    """
    真实 LLM 决策器（接口骨架）。
    兼容 OpenAI / DeepSeek / 通义千问 / 智谱 等所有 OpenAI-format API。

    使用方法（在有 openai 库的环境）：
        llm = OpenAICompatibleLLM(
            api_key="你的key",
            base_url="https://api.deepseek.com",  # 或通义/OpenAI 的地址
            model="deepseek-chat",
        )
        agent = ReActAgent(llm)   # 其余代码完全不变！
    """

    SYSTEM_PROMPT = """你是电商业务助手。你可以调用工具查询订单、物流和售后知识库。
规则：
1. 需要实时数据时必须调用工具，禁止编造订单号、金额或政策。
2. 工具返回失败时如实告知用户，建议转人工。
3. 回答要基于工具返回的真实数据。
"""

    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self._client = None

    def _get_client(self):
        """懒加载 OpenAI 客户端（避免没装库时 import 报错）。"""
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError:
                raise RuntimeError(
                    "需要安装 openai 库：pip install openai\n"
                    "或继续用 MockFunctionCallingLLM（零依赖）"
                )
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        return self._client

    def decide(self, query: str, history: list = None) -> dict:
        """与 Mock 版签名完全一致——Agent 感知不到差别。"""
        history = history or []
        messages = [{"role": "system", "content": self.SYSTEM_PROMPT}]

        # 把工具执行历史喂给 LLM（真实场景这就是多轮 tool message）
        for h in history:
            import json
            messages.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [{
                    "id": f"call_{len(messages)}",
                    "type": "function",
                    "function": {"name": h["tool"], "arguments": json.dumps(h["arguments"], ensure_ascii=False)},
                }],
            })
            messages.append({
                "role": "tool",
                "tool_call_id": f"call_{len(messages)-1}",
                "content": json.dumps(h["observation"], ensure_ascii=False),
            })
        messages.append({"role": "user", "content": query})

        # 调用真实 LLM，传入工具 Schema —— 这就是 Function Calling
        response = self._get_client().chat.completions.create(
            model=self.model,
            messages=messages,
            tools=TOOL_SCHEMAS,     # ← W5/tools.py 定义的三份 Schema 直接用
            tool_choice="auto",     # ← 让 LLM 自己决定调不调、调哪个
        )

        msg = response.choices[0].message
        result = {
            "thought": msg.content or "",
            "tool_calls": [
                {"name": tc.function.name, "arguments": _safe_json(tc.function.arguments)}
                for tc in (msg.tool_calls or [])
            ],
            "final_answer": msg.content or "",
        }
        # 有工具调用时，content 只是思考过程，不算最终答案
        if result["tool_calls"]:
            result["final_answer"] = ""
        return result


def _safe_json(s: str) -> dict:
    """LLM 偶尔返回非标准 JSON，容错解析。"""
    import json
    try:
        return json.loads(s)
    except Exception:
        return {}


def create_llm(mode: str = "mock", **kwargs):
    """
    工厂方法：一行切换 Mock / 真实 LLM。
        create_llm("mock")
        create_llm("openai", api_key="...", base_url="...", model="...")
    """
    if mode == "mock":
        from mock_llm import MockFunctionCallingLLM
        return MockFunctionCallingLLM()
    if mode == "openai":
        required = ["api_key", "base_url", "model"]
        missing = [k for k in required if not kwargs.get(k)]
        if missing:
            raise ValueError(f"真实 LLM 需要参数: {missing}")
        return OpenAICompatibleLLM(**{k: kwargs[k] for k in required})
    raise ValueError(f"未知模式: {mode}")


if __name__ == "__main__":
    llm = create_llm("mock")
    d = llm.decide("C001 消费了多少钱")
    print(f"=== 工厂创建的 Mock LLM ===")
    print(f"思考: {d['thought']}")
    print(f"工具: {d['tool_calls']}")

    # 展示真实 LLM 的接法（不实际调用）
    print(f"\n=== 切换到真实 LLM 的写法（有 key 时取消注释）===")
    print("""llm = create_llm("openai",
    api_key="...",           # 你的 API key
    base_url="https://api.deepseek.com",
    model="deepseek-chat",
)
agent = ReActAgent(llm)      # ← Agent 代码完全不用改""")
