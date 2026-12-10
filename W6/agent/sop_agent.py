#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W6 核心：电商 SOP 智能体（把 W1-W5 打包成一个产品）
==============================================================
这是整个 12 周计划的阶段性成品。前五周各自造零件：
  W1 数据清洗  → 干净的订单数据
  W2 API       → 可查询的订单服务（思想）
  W3 文档切分  → 可检索的知识块
  W4 语义检索  → LSA 向量召回
  W5 Agent     → ReAct 循环 + Function Calling

W6 把它们收拢成一个入口：SOPAgent.ask(问题) → 完整答案 + 决策链路 + 来源溯源。

FDE 认知：客户不关心你用了几个模块，只关心"我问一句，能不能得到可验证的答案"。
把所有内部复杂度封装在一个接口后面，这是交付给客户系统的标准形态。
"""
import sys
from pathlib import Path

# 把 W5 的脚本加入搜索路径（复用 W5 的 Agent/工具，不重复造轮子）
W5_SCRIPTS = Path(__file__).parent.parent.parent / "W5" / "scripts"
if str(W5_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(W5_SCRIPTS))

from mock_llm import MockFunctionCallingLLM
from agent import ReActAgent
from tools import execute_tool


class SOPAgent:
    """
    电商 SOP 智能体——对外只暴露一个 ask() 方法。
    内部串联 W3 知识库 + W4 检索 + W5 ReAct 决策。
    """

    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        # Mock 决策器：零依赖、决策透明。换真 LLM 只改这一行（见 W5/llm_client.py）
        self.llm = MockFunctionCallingLLM()
        # Agent 不写文件日志（Web 场景用内存返回），verbose 关闭避免污染 HTTP 输出
        self.agent = ReActAgent(self.llm, verbose=False, max_iterations=6)

    def ask(self, question: str) -> dict:
        """
        主入口：问题 → 结构化答案。
        返回前端直接可渲染的字典，含决策链路（可观测性）和来源（可溯源）。
        """
        result = self.agent.run(question)

        # 把内部 AgentResult 转成前端友好格式
        trace = []
        sources = []
        for step in result.steps:
            if step["kind"] == "thought":
                trace.append({"type": "think", "text": step["thought"]})
            elif step["kind"] == "action":
                trace.append({"type": "action", "text": f"调用 {step['tool']}({step['arguments']})"})
            elif step["kind"] == "observation":
                obs = step["result"]
                trace.append({
                    "type": "observe",
                    "text": "查询成功" if obs.get("success") else obs.get("error", "查询失败"),
                    "success": obs.get("success", False),
                })
                # 提取来源（知识库答案带 source）
                for ans in obs.get("answers", []):
                    sources.append(ans.get("source", ""))

        return {
            "question": question,
            "answer": result.answer,
            "trace": trace,
            "tools": result.tools_called,
            "sources": list(dict.fromkeys(sources)),  # 去重保序
            "iterations": result.iterations,
        }

    def capabilities(self) -> dict:
        """能力清单——给演示界面展示'这个助手能干什么'。"""
        return {
            "name": "电商 SOP 智能体",
            "description": "用 ReAct Agent 串联订单/物流/知识库，回答可溯源、查不到就降级",
            "tools": [
                {"name": "query_order", "desc": "查客户订单与消费", "example": "C001 消费了多少钱"},
                {"name": "query_logistics", "desc": "查订单物流状态", "example": "订单 O10019 到哪了"},
                {"name": "search_sop", "desc": "查售后/活动知识库", "example": "退货运费谁承担"},
            ],
            "features": ["链式调用", "来源溯源", "查不到如实降级", "能力边界识别"],
        }


if __name__ == "__main__":
    agent = SOPAgent()
    print("=== SOPAgent 能力 ===")
    cap = agent.capabilities()
    print(f"{cap['name']}: {cap['description']}")
    for t in cap["tools"]:
        print(f"  - {t['name']}: {t['desc']}")

    for q in ["订单 O10019 到哪了", "退货运费谁承担", "C001 的订单到哪了", "今天天气怎么样"]:
        r = agent.ask(q)
        print(f"\n{'='*60}")
        print(f"问：{q}")
        print(f"答：{r['answer']}")
        print(f"工具：{r['tools']} | 来源：{r['sources']} | 步骤数：{len(r['trace'])}")
