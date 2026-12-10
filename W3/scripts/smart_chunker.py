#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W3 进阶：智能策略选择器
FDE 认知：真实客户不会告诉你"该用哪种切分"，你要自己判断。
本脚本把对比实验的结论固化为规则：根据文档特征自动选策略。

这是从"我会写三种切分"到"我知道什么时候用哪种"的跨越——
后者才是 FDE 值钱的地方。
"""
from pathlib import Path
import re
from document_loader import Document, load_all
from chunking import chunk_fixed, chunk_by_heading, chunk_semantic, Chunk


def detect_heading_density(doc: Document) -> float:
    """检测标题密度：标题行数 / 总行数。高说明文档结构清晰"""
    lines = [l.strip() for l in doc.text.split("\n") if l.strip()]
    if not lines:
        return 0.0
    heading_pattern = re.compile(r"^(?:[一二三四五六七八九十]+、|\d+\.\s|#{1,3}\s)")
    headings = sum(1 for l in lines if heading_pattern.match(l))
    return headings / len(lines)


def choose_strategy(doc: Document) -> str:
    """
    决策规则（来自实验观察，可在真实项目中用 eval 数据调优）：
    - 表格类(xlsx/csv)        → fixed：每行是一个独立记录，按行切最自然
    - 结构清晰(标题密度>15%)  → heading：保留章节语义边界
    - 聊天/口语(无标题)       → semantic：按话题聚合对话轮次
    - 其他                    → fixed：兜底
    """
    if doc.doc_type in ("xlsx", "xls", "csv"):
        return "fixed"
    density = detect_heading_density(doc)
    if density > 0.15:
        return "heading"
    if "聊天" in doc.source or "对话" in doc.source:
        return "semantic"
    return "fixed"


def smart_chunk(doc: Document) -> tuple:
    """按自动选择的策略切分，返回(chunks, 策略名, 选择理由)"""
    strategy = choose_strategy(doc)
    density = detect_heading_density(doc)
    if strategy == "fixed":
        reason = ("表格数据，按行切分保留记录完整性"
                  if doc.doc_type in ("xlsx", "csv")
                  else "无明确结构，用固定长度兜底")
        chunks = chunk_fixed(doc, size=100, overlap=20)
    elif strategy == "heading":
        reason = f"标题密度 {density:.0%}，章节结构清晰"
        chunks = chunk_by_heading(doc, max_size=300)
    else:
        reason = "对话/口语文本，按话题聚合"
        chunks = chunk_semantic(doc, similarity_threshold=0.15)
    # 给每个chunk标记来源，便于溯源
    for c in chunks:
        c.meta["auto_selected"] = True
    return chunks, strategy, reason


if __name__ == "__main__":
    docs_dir = Path(__file__).parent.parent / "docs"
    docs = load_all(docs_dir)
    print("\n=== 智能策略选择结果 ===")
    for doc in docs:
        chunks, strategy, reason = smart_chunk(doc)
        print(f"\n{doc.source}")
        print(f"  选择策略: {strategy}")
        print(f"  选择理由: {reason}")
        print(f"  生成块数: {len(chunks)}")
        print(f"  首块预览: {chunks[0].text[:70].replace(chr(10),' ')}..." if chunks else "  (无块)")
