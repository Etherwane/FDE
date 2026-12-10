# W1 实战项目：电商数据清洗 + RFM 分析

> FDE 转型 12 周计划 · 第 1 周交付物
> 目标：能独立写数据清洗脚本，能跑多表查询，30 分钟内从原始数据出 RFM 结果。

## 📁 目录结构

```
W1/
├── README.md                  ← 你在这里
├── data/
│   └── raw_orders.csv         ← 模拟脏数据（87 行，含 7 类脏数据）
├── scripts/
│   ├── generate_data.py       ← 生成脏数据（标准库，已跑通 ✅）
│   ├── sql_practice.py        ← SQL 五道题（sqlite3，已跑通 ✅）
│   ├── clean_and_rfm_std.py   ← 清洗+RFM 全流程（标准库版，已跑通 ✅）
│   ├── clean_orders.py        ← pandas 清洗七步法（已跑通 ✅ pandas 3.1.2）
│   └── rfm_analysis.py        ← pandas RFM 分析（已跑通 ✅）
├── sql/                       ← SQL 语句备份
├── notes/
│   └── W1学习笔记.md          ← 逐步骤原理讲解
└── output/
    ├── clean_orders.csv       ← 清洗后数据（已生成 ✅ 51 行）
    └── rfm_result.csv         ← RFM 结果（已生成 ✅ 12 客户）
```

> 💡 **两套实现对照**：`clean_and_rfm_std.py` 用标准库手写（分位数自行实现），
> `clean_orders.py` + `rfm_analysis.py` 用 pandas（`qcut` 分位切分）。
> 两套清洗结果完全一致（87→51行，总消费 49,250.58 元）；
> **RFM 分层有细微差异**（pandas 版高价值 3 人 / 标准库版 2 人）——
> 原因是分位数边界算法不同，这是理解 `qcut` 的绝佳教学点，详见笔记第六节。

## 🚀 快速开始

```bash
# 1. 安装依赖（仅需一次）
pip install pandas openpyxl

# 2. 生成脏数据（已生成，可重跑）
cd scripts && python generate_data.py

# 3. SQL 五道题 —— 零依赖，直接跑
python sql_practice.py

# 4. 清洗 + RFM —— 零依赖兜底版（已验证，推荐先跑这个看结果）
python clean_and_rfm_std.py

# 5. pandas 版（装好 pandas 后跑，对照学习）
python clean_orders.py
python rfm_analysis.py
```

## ✅ 本周交付物清单

- [x] `generate_data.py` —— 能生成带脏数据的样本
- [x] `sql_practice.py` —— 5 道 SQL 题全部跑通（SELECT / GROUP BY / JOIN / 窗口函数 / CTE）
- [x] `clean_and_rfm_std.py` —— 清洗+RFM 全流程跑通，输出干净数据与分层结果
- [x] `W1学习笔记.md` —— 清洗七步法逐步骤原理 + RFM 模型讲解
- [x] `output/clean_orders.csv` —— 51 行有效订单（两套实现一致）
- [x] `output/rfm_result.csv` —— 12 客户分层（pandas 版为最终结果）
- [x] `clean_orders.py` + `rfm_analysis.py` pandas 版跑通（pandas 3.1.2 ✅）
- [ ] 整个目录 push 到 GitHub（当前 rfm_result.csv 为 pandas 版输出）

## 🎯 验收标准

| 检查项 | 达成标志 |
|---|---|
| 数据清洗 | 能从 87 行脏数据清洗出约 60+ 行有效订单 |
| SQL 能力 | 5 道题能不看答案默写 |
| RFM 分析 | 30 分钟内从 raw 数据跑出 rfm_result.csv |
| 原理理解 | 能解释 utf-8-sig / dtype=str / errors=coerce 的作用 |

## 💡 为什么要做这个

这是 FDE 作品集的第一块砖。面试官不看"你学过 pandas"，看"你做过什么"——
一个能从脏数据跑到业务结论的项目，比 10 张证书管用。
