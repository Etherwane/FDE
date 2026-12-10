#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W5 核心：Function Calling 决策器（规则驱动版）
================================================
真实 LLM 在这一步会做什么？
  接收 [用户问题 + 工具Schema + 历史对话] → 输出结构化决策：
    {
      "thought": "用户想知道订单到哪了，应该查物流工具",
      "tool_calls": [{"name": "query_logistics", "arguments": {"order_id": "O10019"}}]
    }
  注意：LLM 只做"决策"，不执行工具。执行是 Agent 的事。

本文件用规则模拟这个决策过程——输出格式和真实 LLM 的 function calling
完全一致（OpenAI 的 tool_calls 结构），所以换成真 LLM 时，
Agent 循环代码一行都不用改，只换这个决策器。

为什么用规则模拟而不是直接接真 LLM？
 1. 零成本、零网络依赖，今天就能跑通完整链路
 2. 决策过程完全透明——你能看清"为什么选这个工具"，这正是教学价值
 3. 真实 LLM 是黑盒，规则版把 function calling 的机制拆开给你看
"""
import re
from typing import Optional


class MockFunctionCallingLLM:
    """
    模拟 LLM 的 function calling 决策。
    真实 LLM 用神经网络生成决策，这里用关键词规则——但输出协议相同。
    """

    # 意图关键词：真实 LLM 靠语义理解，这里靠关键词匹配（教学简化）
    LOGISTICS_KW = ["到哪", "物流", "快递", "发货", "签收", "配送", "运单", "到货", "寄到"]
    ORDER_KW = ["订单", "消费", "买了", "金额", "花了", "总额", "统计", "下单"]
    SOP_KW = ["退货", "退款", "运费", "优惠", "活动", "售后", "政策", "换货",
              "满减", "规则", "多久", "怎么算", "几天", "承担", "差价"]

    def decide(self, query: str, history: list = None) -> dict:
        """
        做一次决策。
        query:   用户当前问题
        history: 之前的 [{"tool": ..., "observation": ...}]，用于多轮链式推理

        返回与真实 LLM function calling 一致的决策结构。
        """
        history = history or []
        intents = self._detect_intents(query)

        # 越界问题：没有任何已知意图 → 不调工具，直接降级回答（防瞎编）
        if not intents:
            return {
                "thought": "这个问题不属于订单/物流/售后知识范围，我没有对应工具，应如实说明能力边界，不能编造答案。",
                "tool_calls": [],
                "final_answer": (
                    "抱歉，我是电商业务助手，目前只能帮您查询订单信息、物流状态和售后政策。"
                    "您刚才的问题超出了我的能力范围，建议咨询相关专业人士。"
                ),
            }

        # 找出已经执行过的工具（避免重复调用同一工具）
        done = {h["tool"] for h in history}

        for tool, args, reason in intents:
            if tool in done:
                continue
            # 多轮链式推理：从历史结果里提取参数
            # 例：用户问"C001的订单到哪了" → 先查订单拿到订单号 → 再查物流
            args = self._resolve_args_from_history(tool, args, history)
            if args is None:  # 缺参数且历史里也找不到 → 如实追问，不瞎编
                return {
                    "thought": f"需要调用 {tool}，但缺少必要参数，且历史结果中找不到，应追问用户。",
                    "tool_calls": [],
                    "final_answer": f"为了帮您查询，请提供更具体的信息（如客户编号 C001 或订单号 O10019）。",
                }
            return {
                "thought": reason,
                "tool_calls": [{"name": tool, "arguments": args}],
            }

        # 所有意图都已执行 → 汇总结果给最终答案
        return {
            "thought": "已收集到所有需要的工具结果，现在汇总成自然语言回答。",
            "tool_calls": [],
            "final_answer": self._compose_answer(query, history),
        }

    def _detect_intents(self, query: str) -> list:
        """识别问题中包含的意图，按执行优先级排序。"""
        intents = []

        has_customer = re.search(r"\bC\d{3}\b", query, re.I)
        has_order = re.search(r"\bO\d{5}\b", query, re.I)
        logistics_hit = any(k in query for k in self.LOGISTICS_KW)
        order_hit = any(k in query for k in self.ORDER_KW)
        sop_hit = any(k in query for k in self.SOP_KW)

        # 特殊场景：给了客户编号 + 要查物流 + 没给订单号 → 链式调用
        # "C001 的订单到哪了" → 先查订单拿订单号 → 再查物流
        # 这正是 Agent 比简单 if-else 强的地方：能根据工具结果决定下一步。
        if has_customer and logistics_hit and not has_order:
            intents.append((
                "query_order",
                {"customer_id": has_customer.group(0).upper()},
                "用户给了客户编号但未给订单号，先从订单系统查出该客户最近的订单号。",
            ))
            intents.append((
                "query_logistics",
                {"order_id": None},  # 参数将从订单结果中提取
                "拿到订单号后，再查物流状态。",
            ))

        # 边界处理：问句里有"退款吗/能退吗/怎么赔"等政策疑问词，且没有具体单号
        # → 这是知识问题（"物流丢件能退款吗"），不是查物流状态
        # 同一个词"物流"在不同语境下意图不同——这正是 Agent 现场要处理的模糊性
        policy_question = any(k in query for k in ["退款吗", "能退", "可退", "怎么赔", "赔偿吗", "能赔"])
        if policy_question and not has_order and not has_customer:
            intents.append((
                "search_sop",
                {"question": query},
                "用户问的是退款/赔偿政策（不是查某单物流），应检索 SOP 知识库。",
            ))
            return intents

        # 优先级1：物流（"订单O10019到哪了"虽然提到订单，但要查物流）
        elif logistics_hit or has_order:
            intents.append((
                "query_logistics",
                {"order_id": has_order.group(0).upper() if has_order else None},
                "用户关心订单配送状态，应调用物流工具查询实时位置。",
            ))

            # 优先级2：订单（有客户编号，或明确要统计订单/消费）
            if has_customer or (order_hit and not logistics_hit):
                intents.append((
                    "query_order",
                    {"customer_id": has_customer.group(0).upper() if has_customer else None},
                    "用户想查客户订单/消费信息，应调用订单工具。",
                ))
        elif has_customer or order_hit:
            intents.append((
                "query_order",
                {"customer_id": has_customer.group(0).upper() if has_customer else None},
                "用户想查客户订单/消费信息，应调用订单工具。",
            ))

        # 优先级3：SOP 知识库
        if sop_hit:
            intents.append((
                "search_sop",
                {"question": query},
                "用户问的是业务规则/政策，应检索 SOP 知识库而非查数据库。",
            ))

        return intents

    def _resolve_args_from_history(self, tool: str, args: dict, history: list) -> Optional[dict]:
        """从历史工具结果中补全缺失参数（链式调用的关键）。"""
        args = dict(args)

        if tool == "query_logistics" and not args.get("order_id"):
            # 用户说了客户编号但没给订单号 → 从之前 query_order 的结果里取最近一单
            for h in history:
                if h["tool"] == "query_order" and h["observation"].get("success"):
                    recent = h["observation"].get("recent_orders", [])
                    if recent:
                        args["order_id"] = recent[0]["order_id"]
                        return args
            return None

        if tool == "query_order" and not args.get("customer_id"):
            # 从物流结果里反查客户编号（物流表暂不含此字段，留接口）
            return None

        # 所有参数齐全才算有效
        if any(v is None for v in args.values()):
            return None
        return args

    def _compose_answer(self, query: str, history: list) -> str:
        """把工具返回的 JSON 结果汇总成人话（真实 LLM 这步是自然语言生成）。"""
        parts = []
        failed = []

        for h in history:
            obs = h["observation"]
            tool = h["tool"]
            if not obs.get("success"):
                failed.append(obs.get("error", "查询失败"))
                continue

            if tool == "query_order":
                parts.append(
                    f"客户 {obs['customer_id']}（{obs['customer_name']}）共有 {obs['order_count']} 笔订单，"
                    f"累计消费 {obs['total_amount']:.2f} 元，平均每单 {obs['average_amount']:.2f} 元。"
                )
                if obs.get("recent_orders"):
                    r = obs["recent_orders"][0]
                    parts.append(f"最近一单 {r['order_id']}（{r['date']}），金额 {r['amount']:.2f} 元，状态{r['status']}。")

            elif tool == "query_logistics":
                parts.append(
                    f"订单 {obs['order_id']} 的物流状态是「{obs['status']}」，"
                    f"承运方 {obs['carrier']}，最近更新于 {obs['last_update']}，位置：{obs['location']}。"
                )

            elif tool == "search_sop":
                ans = obs["answers"][0]
                text = ans["text"].replace("\n", " ")
                parts.append(f"根据知识库：{text[:180]}{'…' if len(text) > 180 else ''}（来源：{ans['source']}）")

        if failed:
            parts.append("另外，" + "；".join(failed) + "。建议转人工客服核实。")
        if not parts:
            parts.append("抱歉，暂时没有查到相关信息，建议转人工客服。")

        return "".join(parts)


if __name__ == "__main__":
    llm = MockFunctionCallingLLM()
    tests = [
        "订单 O10019 到哪了",
        "C001 消费了多少钱",
        "C001 的订单到哪了",  # 需要链式：先订单→再物流
        "退货运费谁承担",
        "今天杭州天气怎么样",  # 越界：不调工具
    ]
    for q in tests:
        d = llm.decide(q)
        print(f"\n问：{q}")
        print(f"  思考：{d['thought']}")
        if d["tool_calls"]:
            for tc in d["tool_calls"]:
                print(f"  决策：调用 {tc['name']}({tc['arguments']})")
        else:
            print(f"  回答：{d['final_answer'][:90]}")
