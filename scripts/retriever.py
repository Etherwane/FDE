#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W4 向量检索器：把 LSA 语义向量做成可用的检索服务
FDE 认知：客户不会说"给我第3个chunk"，他问"退货运费谁出"。
检索器就是把自然语言问题 → 最相关的知识块。

核心能力：
1. 建索引：把切分后的 chunk 全部 embed 成向量
2. 检索：query embed → 余弦相似度 → Top-K
3. 溯源：返回结果带 source 和 chunk_id（客户要能验证）
4. Top-K 调参：K 太小漏召回，K 太大引入噪音
"""
import json
from pathlib import Path
from dataclasses import dataclass
import numpy as np

from embedding import build_lsa_model, cosine_similarity


@dataclass
class SearchResult:
    chunk_id: str
    text: str
    source: str
    score: float
    heading: str = ""

    def __repr__(self):
        return f"<Result score={self.score:.3f} [{self.source}] {self.text[:50]}>"


class VectorRetriever:
    def __init__(self, model, chunks: list):
        self.model = model
        self.chunks = chunks
        # 建索引：所有 chunk 转成语义向量，堆成矩阵
        self.vectors = np.array([model.embed(c["text"]) for c in chunks])
        print(f"  索引建立完成：{len(chunks)} 个 chunk，向量维度 {self.vectors.shape[1]}")

    def search(self, query: str, top_k: int = 3, min_score: float = 0.0) -> list:
        """检索：query → Top-K 相关块（带来源溯源）"""
        q_vec = self.model.embed(query)
        # 批量算余弦相似度（向量化，比循环快）
        norms = np.linalg.norm(self.vectors, axis=1) * np.linalg.norm(q_vec)
        scores = np.dot(self.vectors, q_vec) / np.where(norms > 0, norms, 1)

        # 取 Top-K（argsort 降序）
        top_idx = np.argsort(scores)[::-1][:top_k]
        results = []
        for i in top_idx:
            if scores[i] < min_score:
                continue
            c = self.chunks[i]
            results.append(SearchResult(
                chunk_id=c["chunk_id"],
                text=c["text"],
                source=c["source"],
                score=float(scores[i]),
                heading=c.get("meta", {}).get("heading", ""),
            ))
        return results


def load_chunks(output_dir: Path) -> list:
    """加载 W3 切分结果（用 heading 策略的块，语义最完整）"""
    chunks = []
    for f in sorted(output_dir.glob("*_heading.json")):
        chunks.extend(json.loads(f.read_text(encoding="utf-8")))
    return chunks


if __name__ == "__main__":
    w3_chunks = Path(__file__).parent.parent.parent / "W3" / "output" / "chunks"
    chunks = load_chunks(w3_chunks)
    print(f"加载 {len(chunks)} 个 heading 切分块\n")

    # 用所有块的文本训练 LSA 模型（真实项目：用大量语料预训练，这里用当前语料演示）
    print("=== 训练 LSA 模型 ===")
    corpus = [c["text"] for c in chunks]
    model = build_lsa_model(corpus, dim=20)

    print("\n=== 建立向量索引 ===")
    retriever = VectorRetriever(model, chunks)

    # 模拟真实客户问题
    queries = [
        "退货运费谁承担",
        "质量问题退款多久到账",
        "生鲜坏了能退吗",
        "满减活动怎么算",
        "会员有什么优惠",
    ]
    print("\n=== 检索测试（Top-3）===")
    for q in queries:
        results = retriever.search(q, top_k=3)
        print(f"\n问：{q}")
        for r in results:
            preview = r.text.replace("\n", " ")[:60]
            print(f"  [{r.score:5.3f}] {r.source} | {preview}")
