# W3 实战项目：RAG 第一步——文档处理与切分

> FDE 转型 12 周计划 · 第 3 周交付物
> 目标：把客户给的混乱文档（PDF/Excel/TXT/MD），变成带来源元数据、可检索的知识块。

## 📁 目录结构

```
W3/
├── README.md                      ← 你在这里
├── docs/                          ← 模拟电商 SOP 素材（已脱敏）
│   ├── 售后规则手册.txt            ← 带中文编号标题（1132 字符）
│   ├── 客服聊天记录.md             ← 口语化对话（477 字符）
│   └── 活动政策表.xlsx             ← 7 行活动政策表格
├── scripts/
│   ├── generate_docs.py           ← 生成素材（标准库+openpyxl）
│   ├── document_loader.py         ← 统一文档读取器（含 Document 数据结构）
│   ├── chunking.py                ← 三种切分策略 + 对比分析（核心）
│   └── smart_chunker.py           ← 智能策略选择器（把经验固化成规则）
├── notes/
│   └── W3学习笔记.md              ← 逐步骤原理讲解 + 实测数据
└── output/
    ├── chunking_report.json       ← 三策略对比报告
    └── chunks/                    ← 9 个切分结果文件（3文档×3策略）
```

## 🚀 快速开始

```bash
cd scripts

# 1. 生成素材（已生成，可重跑）
python generate_docs.py

# 2. 测试文档读取器
python document_loader.py

# 3. 运行三种切分策略对比（核心）
python chunking.py

# 4. 智能策略选择
python smart_chunker.py
```

## ✅ 本周交付物清单

- [x] `generate_docs.py` —— 生成 3 份脱敏电商文档（TXT/MD/XLSX）
- [x] `document_loader.py` —— 统一读取器，PDF/Excel/TXT/CSV/MD 五种格式，带来源元数据（PDF 已用 PyMuPDF 2.2 实测中文提取正常）
- [x] `docs/退货政策补充条款.pdf` —— 真实中文 PDF 测试素材（补测用）
- [x] `chunking.py` —— 固定长度/按标题/语义三种切分策略，已跑通生成 82 个 chunk
- [x] `smart_chunker.py` —— 按文档特征自动选策略，3 份文档全部匹配正确
- [x] `W3学习笔记.md` —— 逐步骤原理 + 三种策略实测对比表
- [x] `output/chunking_report.json` —— 对比数据（自然结尾率 13.3% → 64.7% → 96%）

## 📊 核心实测发现

| 策略 | 售后手册自然结尾率 | 问题 |
|---|---|---|
| 固定切分 | 13.3% ❌ | 把"退货政策"劈成"货政策" |
| 按标题 | 64.7% ✅ | 有些标题单独成块，太碎 |
| 语义切分 | 96% ✅ | 表格被塞进一个 552 字符巨块 |

**结论：没有银弹，不同文档适合不同策略**——这就是 FDE 要做的现场判断。
`smart_chunker.py` 把经验固化成规则：表格→fixed、结构清晰→heading、对话→semantic。

## 🎯 验收标准

- 能解释为什么 Excel 要转成"键=值"句子再切分（向量检索靠语义，表格结构是噪音）
- 能说出 metadata（source/loc）为什么必需（回答可溯源，客户要验证 AI 没瞎编）
- 能对着 `chunking_report.json` 讲清"为什么选这个策略"——FDE 的现场说服力

## 💡 为什么要做这个

客户不会给你干净的 Markdown。他们给你 PDF 手册、Excel 政策表、微信聊天记录截图。
FDE 的价值就是**把这种混乱变成可检索、可溯源、能回答业务问题的知识库**——
切分是这一切的地基，切错了后面全错。
