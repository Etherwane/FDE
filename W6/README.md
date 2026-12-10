# W6：项目 1 MVP——电商 SOP 智能体

> 把 W1-W5 的零件装成一个能演示、能讲清业务价值的产品。
> 这是 12 周计划的阶段性成品，也是 FDE 作品集的主打项目。

## 🎯 项目定位

| 项 | 内容 |
|---|---|
| 业务场景 | 电商客服每天重复回答退货政策、运费承担、订单/物流查询 |
| 解决方案 | ReAct Agent + Function Calling + 语义检索，答案可溯源、查不到就降级 |
| 核心亮点 | 链式调用（客户编号→订单号→物流）、决策链路可视化、0% 幻觉 |
| 技术栈 | 前五周全部集成：Python 标准库 / numpy / LSA / ReAct |

## 📁 目录结构

```
W6/
├── README.md                    ← 你在这里
├── agent/
│   └── sop_agent.py             ← 整合引擎：ask() 一个入口封装 W1-W5
├── web/
│   ├── server.py                ← 标准库 Web 服务（零依赖，已跑通）
│   ├── index.html               ← 聊天界面（决策链路可折叠 + 来源徽章）
│   └── app_streamlit.py         ← Streamlit 版（框架对照）
├── notes/
│   ├── W6学习笔记.md            ← 集成方法 + 标准库vs框架 + 生产边界
│   └── 演示视频脚本.md          ← 3 分钟分镜脚本 + 30秒电梯演讲
└── output/
```

## 🚀 运行方式

### 标准库版（推荐先跑这个，零依赖）

```bash
cd web
python server.py 8000
# 浏览器打开 http://127.0.0.1:8000
```

### Streamlit 版（需先装 streamlit）

```bash
pip install streamlit
cd web
streamlit run app_streamlit.py
```

## 🔗 五周集成关系

```
W1 数据清洗 ──────┐
W2 订单数据/API ───┼──→ W6 整合引擎 (SOPAgent)
W3 文档切分 ───────┤        │
W4 LSA 语义检索 ───┤        ├→ 后端：复用 W5 ReAct + 工具
W5 Agent/FC ───────┘        └→ 前端：标准库 / Streamlit 双界面
```

**一句话**：W1-W5 造零件，W6 装整车。

## 📊 验收实测（已跑通）

| 问题 | 工具调用 | 决策链路 | 结果 |
|---|---|---|---|
| 订单 O10019 到哪了 | query_logistics | 2 轮 | ✅ 已签收/顺丰 |
| C001 的订单到哪了 | query_order → query_logistics | 3 轮 7 步 | ✅ 链式调用成功 |
| 退货运费谁承担 | search_sop | 2 轮 | ✅ 带来源溯源 |
| 今天天气怎么样 | 无 | 1 轮 | ✅ 能力边界降级 |

`GET /` → 200（7996 字节），`/api/ask` 四类问题全部正确返回 trace + sources。

Streamlit 版（streamlit 1.68.0）另测：`/_stcore/health` → 200、`/` → 200，
`SOPAgent.ask()` 三类问题（链式/溯源/越界）均返回正确 trace + sources，页面无报错。

## 💡 核心设计

1. **单一入口**：`SOPAgent.ask()` 返回 answer + trace + sources + tools
2. **决策链路可视化**：前端折叠面板展示 think→action→observe，客户能复盘 AI 为什么这么答
3. **来源溯源**：知识库答案标 📚 来源文件，可验证没瞎编
4. **零依赖优先**：标准库版先跑通，Streamlit 版做对照（延续 W2 方法论）

## ⚠️ Demo 到生产的差距（诚实边界）

当前是作品集 Demo，生产化还需：换真 LLM（`llm_client.py` 已留接口）、
真意图分类、会话持久化、鉴权、监控告警、容器化部署。详见学习笔记第五节。

## ✅ 完成清单

- [x] `sop_agent.py` —— 整合引擎，复用 W5 Agent，一个 ask() 入口
- [x] `server.py` + `index.html` —— 标准库 Web 界面，端到端实测通过
- [x] `app_streamlit.py` —— 框架版界面（streamlit 1.68.0 实跑通过）
- [x] `notes/W6学习笔记.md` —— 集成方法 + 双界面对比 + 生产边界
- [x] `notes/演示视频脚本.md` —— 3 分钟分镜 + 30 秒电梯演讲
- [x] Streamlit 版实跑验证 —— `/_stcore/health` 200、`/` 200，三类问题链路正确
- [x] GitHub 推送 —— 远程 `Etherwane/FDE` 同步至 `9e08640`
