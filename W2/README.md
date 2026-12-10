# W2 实战项目：API + Git + Docker

> FDE 转型 12 周计划 · 第 2 周交付物
> 目标：能把脚本变成服务、用容器跑起来，并用 Git 管理代码。

## 📁 目录结构

```
W2/
├── README.md                  ← 你在这里
├── requirements.txt           ← Python 依赖声明
├── Dockerfile                 ← 容器构建文件（多阶段构建）
├── data/
│   └── clean_orders.csv       ← W1 清洗结果（自包含，51 行）
├── app/
│   ├── api_std.py             ← 标准库版 API（零依赖，已跑通 ✅）
│   ├── test_api_std.py        ← 标准库版测试（4/4 通过 ✅）
│   ├── main.py                ← FastAPI 版（已跑通 ✅）
│   ├── test_api_fastapi.py    ← FastAPI 测试（5/5 通过 ✅）
│   └── curl测试命令.md        ← 手动测试命令
├── git_practice/
│   └── git练习手册.md         ← Git 实操手册
└── notes/
    └── W2学习笔记.md          ← 逐步骤原理讲解
```

## 🚀 快速开始

```bash
# 1. 标准库版 API —— 零依赖，立即可跑
cd app
python api_std.py              # 终端1：启动服务

python test_api_std.py         # 终端2：跑测试

# 2. FastAPI 版（依赖已装好，已验证 5/5 通过）
cd app
python -m uvicorn main:app --host 0.0.0.0 --port 8001   # 终端1启动
python test_api_fastapi.py                              # 终端2测试
# 打开 http://127.0.0.1:8001/docs 看自动生成的 Swagger 文档

# 3. Docker（已在 Kali 虚拟机实测通过 ✅）
docker build -t order-api .
docker run -d --name order-api-test -p 8000:8000 order-api
curl http://localhost:8000/health

# 国内网络：Dockerfile 的 FROM 已指向 daocloud 镜像源
# 若用官方源遇到 403/超时，可换：docker.1ms.run / hub.rat.dev
```

## ✅ 本周交付物清单

- [x] `api_std.py` —— 标准库 REST API，3 个接口 + 404 边界，已跑通
- [x] `test_api_std.py` —— 4 个测试用例全部通过
- [x] `main.py` —— FastAPI 版（类型校验 + 自动文档）
- [x] `Dockerfile` —— 多阶段构建 + 健康检查（**已在 Kali 虚拟机 build/run 实测通过**）
- [x] `git练习手册.md` —— commit/branch/merge/PR 完整流程
- [x] **Git 实操完成** —— 3 次提交 + 分支创建/合并/删除，已 push 到 GitHub
- [x] FastAPI 版跑通（fastapi 0.166.0 + uvicorn 0.56.0，5/5 测试通过，含 422 参数校验）
- [x] Swagger 自动文档 `/docs` 可用
- [x] **Docker 实测通过** —— Kali Docker 29.5.3，镜像 240MB，容器健康，4 接口全对（含 404 边界）
- [x] push 到 GitHub（https://github.com/Etherwane/FDE）

## 🎯 验收标准

| 检查项 | 达成标志 |
|---|---|
| API 设计 | 能说清 GET /health 为什么是生产必备 |
| 参数校验 | 能解释 FastAPI 的 `Query(ge=0)` 做了什么 |
| 容器化 | 能解释为什么 Dockerfile 要多阶段构建 |
| Git | 能独立完成 commit → branch → merge 全流程 |

## 💡 为什么要做这个

FDE 的核心职责是"把能力交付到客户现场"。
一个能跑的 API + 一个能构建的容器 = 你可以把任何数据能力打包交付给客户的系统。
Git 则是你在客户现场改代码的安全网——没有它，你连"退回昨天的版本"都做不到。
