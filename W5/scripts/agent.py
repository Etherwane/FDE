#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W5 核心：ReAct Agent 循环
================================================
ReAct = Reasoning + Acting（2022 年 Princeton 论文提出）
循环：思考(Thought) → 行动(Action) → 观察(Observation) → 再思考… → 最终答案

这个循环就是 Agent 和"工作流(Workflow)"的本质区别：
- 工作流：人预先写死步骤 A→B→C，不能变
- Agent：LLM 每一步自己决定下一步做什么，能根据中间结果调整

FDE 认知：客户现场的需求是不确定的——"C001 的订单到哪了"看似一句话，
但可能要先查订单拿编号、再查物流、物流查不到再降级。
这种"动态决策链"只有 Agent 能处理，写死的工作流会遇到意外就崩。

可观测性：每一步都写 JSONL 日志（thought/action/observation）。
FDE 现场客户一定会问"AI 为什么这么回答"，没有日志就没法复盘。
"""
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime

from tools import execute_tool


@dataclass
class AgentResult:
    query: str
    answer: str
    steps: list = field(default_factory=list)
    tools_called: list = field(default_factory=list)
    iterations: int = 0

    def summary(self) -> dict:
        return {
            "query": self.query,
            "answer": self.answer,
            "iterations": self.iterations,
            "tools_called": self.tools_called,
            "steps": len(self.steps),
        }


class ReActAgent:
    """通用 ReAct Agent——不绑定具体 LLM 或工具，全靠协议解耦。"""

    def __init__(self, llm, log_path: Path = None, max_iterations: int = 6, verbose: bool = True):
        self.llm = llm
        self.log_path = log_path
        self.max_iterations = max_iterations
        self.verbose = verbose
        if log_path:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text("", encoding="utf-8")  # 清空旧日志

    def _log(self, record: dict):
        """写结构化日志——生产系统里这就是可观测性的基础。"""
        record["ts"] = datetime.now().isoformat(timespec="seconds")
        if self.log_path:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        if self.verbose:
            self._print_step(record)

    def _print_step(self, r: dict):
        step = r.get("step", "?")
        kind = r["kind"]
        if kind == "thought":
            print(f"  [{step}] 💭 思考：{r['thought'][:80]}")
        elif kind == "action":
            print(f"  [{step}] 🔧 行动：调用 {r['tool']}({r['arguments']})")
        elif kind == "observation":
            ok = "✅" if r["result"].get("success") else "❌"
            preview = json.dumps(r["result"], ensure_ascii=False)[:100]
            print(f"  [{step}] 👁 观察：{ok} {preview}")
        elif kind == "final":
            print(f"  [{step}] ✅ 最终答案：{r['answer'][:100]}")

    def run(self, query: str) -> AgentResult:
        """执行 Agent 循环，直到给出最终答案或达到最大迭代数。"""
        history = []       # 累积的观察结果，传给下一轮决策
        all_steps = []
        tools_called = []
        answer = ""
        step = 0

        print(f"\n{'='*60}")
        print(f"用户问题：{query}")
        print(f"{'='*60}")

        for iteration in range(1, self.max_iterations + 1):
            t0 = time.time()

            # ---------- 1. Thought：让 LLM 决策下一步 ----------
            decision = self.llm.decide(query, history)
            step += 1
            thought_rec = {
                "step": step, "kind": "thought", "iteration": iteration,
                "thought": decision.get("thought", ""),
            }
            self._log(thought_rec)
            all_steps.append(thought_rec)

            # ---------- 2. 没有工具调用 → 给出最终答案 ----------
            tool_calls = decision.get("tool_calls", [])
            if not tool_calls:
                answer = decision.get("final_answer", "（未生成答案）")
                step += 1
                final_rec = {"step": step, "kind": "final", "answer": answer,
                             "duration_ms": round((time.time() - t0) * 1000, 1)}
                self._log(final_rec)
                all_steps.append(final_rec)
                break

            # ---------- 3. Action + Observation：执行工具，拿结果 ----------
            for tc in tool_calls:
                name, args = tc["name"], tc["arguments"]
                tools_called.append(name)
                step += 1
                action_rec = {"step": step, "kind": "action", "tool": name,
                              "arguments": args, "iteration": iteration}
                self._log(action_rec)
                all_steps.append(action_rec)

                result = execute_tool(name, args)

                step += 1
                obs_rec = {"step": step, "kind": "observation", "tool": name,
                           "result": result, "iteration": iteration}
                self._log(obs_rec)
                all_steps.append(obs_rec)

                # 把结果加入历史，供下一轮决策（链式调用的关键）
                history.append({"tool": name, "arguments": args, "observation": result})
        else:
            # 达到最大迭代还没结束 → 强制收尾，绝不无限循环
            answer = "抱歉，查询步骤过多，我暂时无法给出可靠答案，建议转人工客服。"
            step += 1
            final_rec = {"step": step, "kind": "final", "answer": answer, "forced": True}
            self._log(final_rec)
            all_steps.append(final_rec)

        return AgentResult(query=query, answer=answer, steps=all_steps,
                           tools_called=tools_called, iterations=iteration)


if __name__ == "__main__":
    from mock_llm import MockFunctionCallingLLM

    agent = ReActAgent(MockFunctionCallingLLM(),
                       log_path=Path(__file__).parent.parent / "output" / "agent_log.jsonl")

    # 单工具
    agent.run("订单 O10019 到哪了")
    # 链式工具：先订单 → 再物流（验证动态决策）
    agent.run("C001 的订单到哪了")
    # 知识库 + 降级
    agent.run("退货运费谁承担")
    # 越界问题（不调工具）
    agent.run("今天杭州天气怎么样")
