#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W4 核心：LSA 语义向量化器（真正的语义相似度，非 bigram 字面重叠）
FDE 认知：客户问"运费谁承担"，文档写的是"退货运费由卖家支付"——
字面没有共同词，但语义相关。bigram 抓不到，语义向量可以。

LSA (Latent Semantic Analysis) 原理：
1. 构建 词-文档矩阵（TF-IDF 加权）—— 行是词，列是文档
2. SVD 降维 —— 把高维稀疏矩阵压缩到低维稠密语义空间
3. 降维后的文档列向量 = 语义向量，可直接算余弦相似度

为什么 SVD 能捕捉语义？
—— 它把"经常出现在相似文档里的词"映射到相近的维度。
   "退货"和"退款"如果总在类似语境出现，它们在语义空间里就靠近。
   这就是 distributional semantics（分布语义学）：词的含义由它出现的上下文决定。

零外部依赖（只用 numpy），是理解 embedding 本质的最佳教学实现。
真实项目升级路径见笔记：sentence-transformers + BGE-M3。
"""
import re
import numpy as np
from dataclasses import dataclass


def tokenize(text: str) -> list:
    """
    中文分词（轻量版）：用字符 bigram + 连续英文/数字串。
    为什么不用 jieba？—— 零依赖优先，且 bigram 对 LSA 足够（SVD 会做语义聚合）。
    真实项目应换 jieba/HanLP 分词，效果更好。
    """
    # 英文/数字作为完整词
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    # 中文字符 bigram（相邻两字），捕获局部语义
    chars = re.findall(r"[\u4e00-\u9fa5]", text)
    bigrams = [chars[i] + chars[i + 1] for i in range(len(chars) - 1)]
    return words + bigrams


@dataclass
class LSAModel:
    """训练好的 LSA 模型：词表 + IDF + 语义空间"""
    vocab: dict          # 词 -> 列索引
    idf: np.ndarray      # 每个词的逆文档频率
    semantic_basis: np.ndarray  # SVD 的右奇异向量（语义空间基）
    dim: int             # 降维维度

    def embed(self, text: str) -> np.ndarray:
        """把任意文本转成语义向量"""
        tokens = tokenize(text)
        vec = np.zeros(len(self.vocab))
        for t in tokens:
            if t in self.vocab:
                vec[self.vocab[t]] += 1
        # TF-IDF 加权
        vec = vec * self.idf
        # 投影到语义空间（V × dim）
        return vec @ self.semantic_basis


def build_lsa_model(corpus: list, dim: int = 50) -> LSAModel:
    """
    从语料训练 LSA 模型。
    corpus: list[str]，每篇文档一个字符串
    dim: 语义空间维度（通常 50-300，远小于词表大小）
    """
    # 1. 分词建词表
    doc_tokens = [tokenize(doc) for doc in corpus]
    vocab_set = set()
    for tokens in doc_tokens:
        vocab_set.update(tokens)
    vocab = {w: i for i, w in enumerate(sorted(vocab_set))}
    n_words = len(vocab)
    n_docs = len(corpus)

    # 2. 构建词-文档矩阵（TF）+ IDF
    tf = np.zeros((n_words, n_docs))
    doc_freq = np.zeros(n_words)
    for d, tokens in enumerate(doc_tokens):
        for t in tokens:
            if t in vocab:
                tf[vocab[t], d] += 1
        for w in set(tokens):
            if w in vocab:
                doc_freq[vocab[w]] += 1
    # IDF = log(N / (1 + df))，平滑避免除零
    idf = np.log((n_docs + 1) / (1 + doc_freq)) + 1

    # 3. TF-IDF 矩阵
    tfidf = tf * idf[:, np.newaxis]

    # 4. SVD 降维 —— 核心！
    # 对词-文档矩阵做 SVD：X = U Σ V^T
    # X 形状 (n_words, n_docs)，所以 U 形状 (n_words, n_words) 是"词空间"的基。
    # 取 U 的前 dim 列 = 词从高维稀疏空间投影到低维语义空间的基。
    # 任何文本的 TF-IDF 词向量乘以这个基，就得到语义向量。
    # full_matrices=False 省内存。
    U, S, Vt = np.linalg.svd(tfidf, full_matrices=False)
    actual_dim = min(dim, U.shape[1])
    semantic_basis = U[:, :actual_dim]  # 形状: (n_words, actual_dim)

    print(f"  词表大小: {n_words}, 文档数: {n_docs}, 语义维度: {actual_dim}")
    print(f"  前5个奇异值: {np.round(S[:5], 2)}")
    return LSAModel(vocab=vocab, idf=idf, semantic_basis=semantic_basis, dim=actual_dim)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """余弦相似度：方向一致=1，无关=0，相反=-1"""
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / norm) if norm > 0 else 0.0


if __name__ == "__main__":
    # 教学演示：证明 LSA 能捕捉"字面不同但语义相关"
    corpus = [
        "退货运费由卖家承担，买家无需支付",
        "质量问题可以退款，钱原路返回",
        "物流丢件赔偿全额退款给买家",
        "优惠活动满300减50，仅限本月",
        "会员日享受95折优惠，积分翻倍",
    ]
    print("=== 训练 LSA 模型 ===")
    model = build_lsa_model(corpus, dim=3)

    print("\n=== 文档语义向量（3维）===")
    doc_vecs = [model.embed(d) for d in corpus]
    for i, (d, v) in enumerate(zip(corpus, doc_vecs)):
        print(f"  文档{i}: {np.round(v, 2)}  | {d[:30]}")

    print("\n=== 语义相似度矩阵 ===")
    print("       " + " ".join(f"D{i}" for i in range(len(corpus))))
    for i, vi in enumerate(doc_vecs):
        row = [f"{cosine_similarity(vi, vj):5.2f}" for vj in doc_vecs]
        print(f"  D{i}   " + " ".join(row))

    print("\n=== 关键验证 ===")
    # "退货运费" 和 "退款" 字面完全不同，但都在讲"钱的处理"
    q1 = model.embed("运费谁承担")
    q2 = model.embed("退款多久到账")
    q3 = model.embed("优惠活动")
    print(f"  '运费谁承担' vs 文档0(退货运费): {cosine_similarity(q1, doc_vecs[0]):.3f}")
    print(f"  '运费谁承担' vs 文档3(优惠活动): {cosine_similarity(q1, doc_vecs[3]):.3f}")
    print(f"  '退款多久到账' vs 文档2(全额退款): {cosine_similarity(q2, doc_vecs[2]):.3f}")
    print(f"  '优惠活动' vs 文档4(会员日优惠): {cosine_similarity(q3, doc_vecs[4]):.3f}")
