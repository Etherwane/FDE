# W4 实战项目：Embedding 与向量检索

> FDE 转型 12 周计划 · 第 4 周交付物
> 目标：把 W3 的 bigram 字面重叠，换成真正的语义向量检索，并用 eval 数据证明效果。

## 📁 目录结构

```
W4/
├── README.md
├── scripts/
│   ├── embedding.py        ← LSA 语义向量化器（TF-IDF + SVD，核心）
│   ├── retriever.py        ← 向量检索器（余弦相似度 + Top-K + 溯源）
│   └── eval_compare.py     ← bigram vs LSA 评测对比（12 个问题）
├── notes/
│   └── W4学习笔记.md       ← LSA 原理 + SVD 直觉 + 诚实的结果分析
└── output/
    └── eval_report.json    ← 评测报告
```

## 🚀 快速开始

```bash
cd scripts
python embedding.py       # LSA 原理演示：证明"字面不同但语义相关"
python retriever.py       # 向量检索：5 个真实问题 Top-3
python eval_compare.py    # 评测：bigram vs LSA，12 个问题
```

## ✅ 本周交付物

- [x] `embedding.py` —— LSA 向量化器（numpy 手写 TF-IDF + SVD），零外部依赖
- [x] `retriever.py` —— 向量检索 + Top-K + 来源溯源，5 个问题验证
- [x] `eval_compare.py` —— 12 问题评测集，bigram vs LSA 对比
- [x] `W4学习笔记.md` —— 逐步骤原理（分布语义学、SVD 直觉、混合召回）
- [x] `output/eval_report.json` —— 评测数据

## 📊 实测结果（诚实版）

| 检索器 | Top-1 | Top-3 |
|---|---|---|
| bigram（W3） | 75% | 92% |
| **LSA（W4）** | **92%** | 92% |

LSA 总体领先，但**不是全胜**：
- ✅ 赢在"问法与文档用词不同"（"退货运费谁承担" → 命中"运费承担"块）
- ❌ 输在"高频词干扰"（"商品坏了卖家负责运费吗" → "运费"匹配到错误块）

**结论：没有银弹，生产环境应混合召回（字面+语义+rerank）**。
这正是 FDE 的现场判断力——知道每种方法的边界，组合出稳健方案。

## 💡 为什么用 LSA 而不是 BGE-M3

本机网速约 20-30KB/s，下载 torch(~800MB) + BGE 模型(~1GB) 要按天算。
LSA 用零依赖把"语义向量 + eval 方法论"完整走通。
升级路径：把 `embedding.py` 的 `embed()` 换成 sentence-transformers，其余代码不动。
详见学习笔记第五节。

## 🎯 验收标准

- 能讲清 TF-IDF → SVD → 余弦相似度的完整链路
- 能用"城市地图/PCA"类比解释降维
- 能对着 `eval_report.json` 讲清"为什么混合召回更稳"——FDE 用数据说服客户
