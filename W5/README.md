# W5：Agent + Function Calling

> 让 AI 自己决定调用哪个工具，并串起多步操作——从"会回答"到"会做事"。

## 🎯 本周目标

| 维度 | 内容 |
|---|---|
| 核心能力 | ReAct Agent 循环 + Function Calling 工具调用 + 链式决策 + 降级防瞎编 |
| 交付物 | 5 个脚本（工具/决策器/Agent/接口层/评测）+ 学习笔记 + 评测报告 + 决策日志 |
| 源码 | `https://github.com/Etherwane/FDE`（W5/ 目录） |

## 📁 目录结构

```
W5/
├── README.md                  ← 你在这里
├── notes/
│   └── W5学习笔记.md          ← 逐步骤原理讲解（先看结果再追溯方法）
├── scripts/
│   ├── tools.py               ← 3 个工具 + Function Schema + 执行入口
│   ├── mock_llm.py            ← 规则驱动的 Function Calling 决策器
│   ├── agent.py               ← ReAct 循环 + JSONL 日志 + 终止保护
│   ├── llm_client.py          ← 真实 LLM 接口（一行切换 Mock/真模型）
│   └── eval_agent.py          ← 10 题评测集 + 三指标报告
├── data/
│   ├── clean_orders.csv       ← 订单数据（来自 W2）
│   └── logistics.json         ← 模拟物流表（首次运行自动生成）
└── output/
    ├── agent_log.jsonl        ← Agent 逐步决策日志
    ├── eval_log.jsonl         ← 评测运行日志
    └── eval_report.json       ← 评测结果
```

## 🚀 运行方式

```bash
cd scripts

# 1. 先看工具集（3 个工具 + Schema）
python tools.py

# 2. 看 Function Calling 决策（LLM 输出什么）
python mock_llm.py

# 3. 跑完整 Agent 循环（核心，含链式调用演示）
python agent.py

# 4. 跑评测（10 题 + 三指标）
python eval_agent.py

# 5. 看换真实 LLM 的接法
python llm_client.py
```

零外部依赖（只用 Python 标准库 + numpy，W4 已装）。**不需要 API key、不需要网络**。

## 📊 实测结果

评测 10 题覆盖单工具/链式/降级/越界：

| 指标 | 结果 |
|---|---|
| 工具选择准确率 | **100%** |
| 内容准确率 | **100%** |
| 幻觉率 | **0%**（查不到时如实降级，不编造） |
| 链式成功率 | **100%**（C001→查订单→拿编号→查物流） |

完整报告见 `output/eval_report.json`。

## 🔗 与前几周的关系

```
W1 数据清洗 ──→ W2 API（订单数据）──→ W3 文档切分 ──→ W4 语义检索
                      ↓                      ↓
                      └────────→ W5 Agent ←──┘
                            工具1: query_order   (用 W2 数据)
                            工具2: query_logistics
                            工具3: search_sop    (用 W3+W4 检索器)
```

**W5 把前四周的成品串起来了**：Agent 调用订单 API、查物流、用语义检索查知识库。
这就是作品集里最值钱的一段——**不是孤立的玩具 Demo，而是逐步搭起来的系统**。

## 💡 核心方法

1. **先看结果**：跑 `agent.py` 看完整决策链路（含链式调用）
2. **再追溯方法**：读 `notes/W5学习笔记.md` 逐步骤拆 ReAct 循环
3. **最后看边界**：`eval_agent.py` 里"物流丢件能退款吗"的翻车与修复

## ⚙️ 换真实 LLM（有 key 的环境）

```python
from llm_client import create_llm
from agent import ReActAgent

llm = create_llm("openai",
    api_key="你的key",
    base_url="https://api.deepseek.com",  # 或通义/智谱/OpenAI
    model="deepseek-chat",
)
agent = ReActAgent(llm)   # ← Agent 代码不用改
```

只需改决策器，工具和 Agent 循环一行不动——面向接口编程的实际价值。

## ✅ 完成清单

- [x] `tools.py` —— 3 个工具 + Function Schema，自检全通过
- [x] `mock_llm.py` —— Function Calling 决策，支持链式参数补全
- [x] `agent.py` —— ReAct 循环，JSONL 日志，max_iterations 保护
- [x] `llm_client.py` —— 真实 LLM 接口骨架，工厂一行切换
- [x] `eval_agent.py` —— 10 题评测，100% 准确率 / 0% 幻觉
- [x] `notes/W5学习笔记.md` —— ReAct 原理 + 逐步骤拆解 + 翻车复盘
- [x] 推送到 GitHub（Etherwane/FDE）
