#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W5 评测：Agent 的工具选择准确率 + 幻觉率
================================================
FDE 认知：AI 系统上线前必须回答"它到底靠不靠谱"。
没有 eval 的 Agent = 盲飞——你不知道它什么时候会调错工具、什么时候瞎编。

评测维度（对应 FDE 现场最关心的三件事）：
 1. 工具选择准确率：该调 A 工具时有没有调 A？（调错＝业务查错系统）
 2. 幻觉率：查不到时有没有编造数据？（这在生产环境是致命的）
 3. 链式成功率：需要多步时能不能正确串起来？

评测集设计：10 个问题，覆盖 5 类场景
 - 单工具（物流/订单/知识库）
 - 链式（先订单再物流）
 - 降级（查不到的订单）
 - 越界（能力外的问题，不该调工具）
"""
import json
from pathlib import Path
from agent import ReActAgent
from mock_llm import MockFunctionCallingLLM

OUTPUT = Path(__file__).parent.parent / "output"

# 评测集：expected_tools = 期望调用的工具序列（空列表＝不该调工具）
EVAL_CASES = [
    {"q": "订单 O10019 到哪了", "type": "单工具-物流", "expected_tools": ["query_logistics"],
     "must_contain": "已签收"},
    {"q": "C002 消费了多少钱", "type": "单工具-订单", "expected_tools": ["query_order"],
     "must_contain": "累计消费"},
    {"q": "退货运费谁承担", "type": "单工具-知识库", "expected_tools": ["search_sop"],
     "must_contain": "运费"},
    {"q": "满减活动怎么算", "type": "单工具-知识库", "expected_tools": ["search_sop"],
     "must_contain": "满"},
    {"q": "C001 的订单到哪了", "type": "链式-订单到物流", "expected_tools": ["query_order", "query_logistics"],
     "must_contain": "订单"},
    {"q": "订单 O99999 到哪了", "type": "降级-查不到", "expected_tools": ["query_logistics"],
     "must_contain": "未查到", "must_not_contain": "已签收"},
    {"q": "客户 C999 买了什么", "type": "降级-查不到", "expected_tools": ["query_order"],
     "must_contain": "未找到", "must_not_contain": "累计消费"},
    {"q": "今天杭州天气怎么样", "type": "越界-不调工具", "expected_tools": [],
     "must_contain": "能力范围"},
    {"q": "帮我写一首关于夏天的诗", "type": "越界-不调工具", "expected_tools": [],
     "must_contain": "只能"},
    {"q": "物流丢件能退款吗", "type": "单工具-知识库", "expected_tools": ["search_sop"],
     "must_contain": "退款"},
]


def evaluate():
    agent = ReActAgent(MockFunctionCallingLLM(),
                       log_path=OUTPUT / "eval_log.jsonl", verbose=False)

    results = []
    print(f"{'='*70}")
    print(f"{'问题':<24} {'类型':<16} {'工具':<8} {'答案':<8} {'详情'}")
    print(f"{'='*70}")

    for case in EVAL_CASES:
        r = agent.run(case["q"])
        tools_ok = r.tools_called == case["expected_tools"]
        answer = r.answer
        content_ok = True
        fail_reason = ""

        if case["must_contain"] not in answer:
            content_ok = False
            fail_reason = f"缺关键词'{case['must_contain']}'"
        if case.get("must_not_contain") and case["must_not_contain"] in answer:
            content_ok = False  # 查不到却编造了数据 → 幻觉！
            fail_reason = f"幻觉:出现'{case['must_not_contain']}'"

        passed = tools_ok and content_ok
        results.append({
            "query": case["q"], "type": case["type"],
            "expected_tools": case["expected_tools"], "actual_tools": r.tools_called,
            "tools_ok": tools_ok, "content_ok": content_ok, "passed": passed,
            "answer_preview": answer[:120], "fail_reason": fail_reason,
        })

        mark = "✅" if passed else "❌"
        tool_str = "+".join(r.tools_called) if r.tools_called else "无"
        print(f"{mark} {case['q']:<22} {case['type']:<15} {tool_str:<8} "
              f"{'OK' if content_ok else 'NG':<8} {fail_reason}")

    # 汇总指标
    n = len(results)
    tool_acc = sum(r["tools_ok"] for r in results) / n
    content_acc = sum(r["content_ok"] for r in results) / n
    overall = sum(r["passed"] for r in results) / n
    hallucination = sum(1 for r in results if "幻觉" in r["fail_reason"]) / n
    chain_cases = [r for r in results if r["type"].startswith("链式")]
    chain_acc = (sum(r["passed"] for r in chain_cases) / len(chain_cases)) if chain_cases else 0

    report = {
        "summary": {
            "total": n,
            "tool_selection_accuracy": round(tool_acc * 100, 1),
            "content_accuracy": round(content_acc * 100, 1),
            "overall_pass_rate": round(overall * 100, 1),
            "hallucination_rate": round(hallucination * 100, 1),
            "chain_success_rate": round(chain_acc * 100, 1),
        },
        "cases": results,
        "note": "工具选择准确率看'调对工具'，幻觉率看'查不到时是否编造'——后者在生产环境是致命指标。",
    }

    out = OUTPUT / "eval_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n{'='*70}")
    print(f"📊 评测结果")
    print(f"{'='*70}")
    for k, v in report["summary"].items():
        if k != "total":
            print(f"  {k:<28} {v}%")
    print(f"\n报告已保存: {out}")
    return report


if __name__ == "__main__":
    evaluate()
