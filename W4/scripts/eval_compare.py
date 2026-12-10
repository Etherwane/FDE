#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W4 评测：bigram 字面重叠 vs LSA 语义向量，谁检索更准？
FDE 认知：没有 eval 的 AI 系统 = 盲飞。用数据说话，不靠"感觉效果不错"。

评测方法：
1. 设计 10 个真实业务问题 + 人工标注的正确答案块（ground truth）
2. 两种检索器分别跑，看 Top-1/Top-3 命中率
3. 重点看"字面不同但语义相关"的问题——这是 bigram 的死穴

bigram 检索器：复用 W3 的字符 bigram Jaccard
LSA 检索器：W4 的语义向量余弦
"""
import json
import re
from pathlib import Path
import numpy as np

from embedding import build_lsa_model, cosine_similarity

# ============ 评测集：问题 + 期望命中的关键词（ground truth）============
# 用"答案应包含的关键词"而非固定 chunk_id，因为切分策略会变
EVAL_SET = [
    {"q": "退货运费谁承担", "must_contain": "运费承担", "type": "字面相近"},
    {"q": "质量问题退款多久到账", "must_contain": "退款", "type": "字面相近"},
    {"q": "生鲜坏了能退吗", "must_contain": "生鲜", "type": "字面相近"},
    {"q": "满减活动怎么算", "must_contain": "满300减50", "type": "字面相近"},
    {"q": "七天无理由退货条件", "must_contain": "七天无理由", "type": "字面相近"},
    {"q": "换货运费谁出", "must_contain": "换货运费", "type": "字面相近"},
    {"q": "物流丢件怎么办", "must_contain": "丢件", "type": "字面相近"},
    {"q": "钱多久能退回账户", "must_contain": "退款", "type": "语义改写"},  # "钱退回"≠"退款"字面
    {"q": "买贵了能退差价吗", "must_contain": "退款", "type": "语义改写"},  # 无直接答案，看是否乱匹配
    {"q": "优惠券抵扣的部分退现金吗", "must_contain": "优惠券", "type": "语义改写"},
    {"q": "商品坏了卖家负责运费吗", "must_contain": "质量问题退货", "type": "语义改写"},  # "商品坏了"≈"质量问题"，"负责运费"≈"运费由卖家承担"
    {"q": "收货七天之内不满意", "must_contain": "七天无理由退货", "type": "语义改写"},  # 口语化表达
]


# ============ bigram 检索器（W3 基线）============
def bigram_search(chunks, query, top_k=3):
    def bigrams(s):
        s = re.sub(r"\s+", "", s)
        return {s[i:i+2] for i in range(len(s)-1)}
    q_bg = bigrams(query)
    scored = []
    for c in chunks:
        c_bg = bigrams(c["text"])
        union = q_bg | c_bg
        sim = len(q_bg & c_bg) / len(union) if union else 0
        scored.append((sim, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:top_k]


# ============ LSA 检索器（W4）============
def lsa_search(model, vectors, chunks, query, top_k=3):
    from retriever import VectorRetriever
    r = VectorRetriever.__new__(VectorRetriever)
    r.model, r.chunks, r.vectors = model, chunks, vectors
    return r.search(query, top_k=top_k)


def hit(result_text, must_contain):
    """判断结果是否命中：答案文本包含关键词"""
    return must_contain in result_text


if __name__ == "__main__":
    w3_chunks = Path(__file__).parent.parent.parent / "W3" / "output" / "chunks"
    chunks = []
    for f in sorted(w3_chunks.glob("*_heading.json")):
        chunks.extend(json.loads(f.read_text(encoding="utf-8")))
    print(f"加载 {len(chunks)} 个 chunk\n")

    # 训练 LSA
    corpus = [c["text"] for c in chunks]
    model = build_lsa_model(corpus, dim=20)
    vectors = np.array([model.embed(c["text"]) for c in chunks])

    # 跑评测
    print("\n=== 评测对比（10 个问题）===")
    print(f"{'问题':<22} {'类型':<8} {'bigram Top1':<12} {'LSA Top1':<12}")
    print("-" * 60)
    bg_top1 = bg_top3 = lsa_top1 = lsa_top3 = 0
    detail = []

    for item in EVAL_SET:
        q, kw, qtype = item["q"], item["must_contain"], item["type"]
        bg_res = bigram_search(chunks, q, top_k=3)
        lsa_res = lsa_search(model, vectors, chunks, q, top_k=3)

        bg_hit1 = hit(bg_res[0][1]["text"], kw) if bg_res else False
        bg_hit3 = any(hit(c["text"], kw) for _, c in bg_res)
        lsa_hit1 = hit(lsa_res[0].text, kw) if lsa_res else False
        lsa_hit3 = any(hit(r.text, kw) for r in lsa_res)

        bg_top1 += bg_hit1; bg_top3 += bg_hit3
        lsa_top1 += lsa_hit1; lsa_top3 += lsa_hit3

        bg_mark = "✓" if bg_hit1 else "✗"
        lsa_mark = "✓" if lsa_hit1 else "✗"
        print(f"{q:<22} {qtype:<8} {bg_mark:<12} {lsa_mark:<12}")
        detail.append({
            "question": q, "type": qtype, "keyword": kw,
            "bigram_top1": bg_hit1, "bigram_top3": bg_hit3,
            "lsa_top1": lsa_hit1, "lsa_top3": lsa_hit3,
        })

    n = len(EVAL_SET)
    print("-" * 60)
    print(f"\nbigram  Top-1: {bg_top1}/{n} = {bg_top1/n*100:.0f}%   Top-3: {bg_top3}/{n} = {bg_top3/n*100:.0f}%")
    print(f"LSA     Top-1: {lsa_top1}/{n} = {lsa_top1/n*100:.0f}%   Top-3: {lsa_top3}/{n} = {lsa_top3/n*100:.0f}%")

    # 按类型分组看
    bg_sem = [d for d in detail if d["type"] == "语义改写"]
    print(f"\n语义改写类问题（bigram 的死穴）：")
    print(f"  bigram Top-1: {sum(d['bigram_top1'] for d in bg_sem)}/{len(bg_sem)}")
    print(f"  LSA    Top-1: {sum(d['lsa_top1'] for d in bg_sem)}/{len(bg_sem)}")

    # 保存报告
    report = {
        "summary": {
            "bigram_top1": f"{bg_top1}/{n}", "bigram_top3": f"{bg_top3}/{n}",
            "lsa_top1": f"{lsa_top1}/{n}", "lsa_top3": f"{lsa_top3}/{n}",
        },
        "details": detail,
    }
    out = Path(__file__).parent.parent / "output" / "eval_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n报告已保存：{out}")
