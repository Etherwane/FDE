#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W3 核心：三种切分策略实现
FDE 认知：切分质量决定 RAG 检索的下限。垃圾切分，后面用再好的模型也救不回来。

三种策略：
1. fixed_size  —— 固定长度切分（最简单，效果最差）
2. by_heading  —— 按标题切分（保留语义边界，推荐）
3. semantic    —— 语义切分（相邻段落相似度聚合，效果最好但最复杂）

每个 chunk 都带 metadata（来源+位置），这是"回答可溯源"的基础。
"""
import re
from dataclasses import dataclass, field, asdict
from typing import Dict, List
import json

from document_loader import Document


@dataclass
class Chunk:
    text: str
    chunk_id: str
    source: str
    strategy: str
    meta: Dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


# ============ 策略1：固定长度切分 ============
def chunk_fixed(doc: Document, size: int = 100, overlap: int = 20) -> List[Chunk]:
    """
    每 size 字符切一块，块间重叠 overlap 字符。
    优点：实现简单、块大小均匀。
    缺点：可能把一个完整规则从中间劈开——"运费由卖家承担"被切成"运费由卖"+"家承担"。
    """
    chunks = []
    text = doc.text
    step = size - overlap
    idx = 0
    n = 0
    while idx < len(text):
        piece = text[idx:idx + size]
        if piece.strip():
            chunks.append(Chunk(
                text=piece.strip(),
                chunk_id=f"{doc.source}-fixed-{n:03d}",
                source=doc.source,
                strategy="fixed",
                meta={"start_char": idx, "end_char": idx + len(piece)},
            ))
            n += 1
        idx += step
    return chunks


# ============ 策略2：按标题切分 ============
def chunk_by_heading(doc: Document, max_size: int = 300) -> List[Chunk]:
    """
    识别中文编号标题（一、二、三、 / 1. 2. 3. / # 标题）作为切分边界。
    同一标题下的内容合并，超长时再按段落切。
    优点：语义完整，一个 chunk 就是一个完整知识点（如"七天无理由退货"）。
    这是 FDE 现场最常用的策略——因为业务文档都有清晰的章节结构。
    """
    # 中文数字标题 或 数字点标题 或 Markdown 标题
    heading_pattern = re.compile(
        r"^(?:[一二三四五六七八九十]+、|\d+\.\s|#{1,3}\s)"
    )
    lines = doc.text.split("\n")
    sections = []
    current_title = "（开头）"
    current_lines = []

    for line in lines:
        stripped = line.strip()
        if heading_pattern.match(stripped):
            if current_lines:
                sections.append((current_title, "\n".join(current_lines)))
            current_title = stripped
            current_lines = [stripped]
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_title, "\n".join(current_lines)))

    chunks = []
    for n, (title, content) in enumerate(sections):
        # 超长段落再按 max_size 切（保留标题前缀）
        if len(content) > max_size:
            sub = content[:max_size]
            rest = content[max_size:]
            chunks.append(Chunk(
                text=sub.strip(), chunk_id=f"{doc.source}-heading-{n:03d}",
                source=doc.source, strategy="heading",
                meta={"heading": title},
            ))
            if rest.strip():
                chunks.append(Chunk(
                    text=title + "\n（续）\n" + rest.strip(),
                    chunk_id=f"{doc.source}-heading-{n:03d}b",
                    source=doc.source, strategy="heading",
                    meta={"heading": title, "continued": True},
                ))
        elif content.strip():
            chunks.append(Chunk(
                text=content.strip(), chunk_id=f"{doc.source}-heading-{n:03d}",
                source=doc.source, strategy="heading",
                meta={"heading": title},
            ))
    return chunks


# ============ 策略3：语义切分 ============
def chunk_semantic(doc: Document, similarity_threshold: float = 0.3) -> List[Chunk]:
    """
    简化版语义切分：用字符 n-gram 的重叠率近似段落相似度。
    相邻段落相似度高于阈值就合并，低于则断开。
    真实项目用 embedding 算余弦相似度（W4 会做），这里用标准库近似——
    目的是让你理解"语义切分的本质是：讨论同一话题的段落放在一起"。

    为什么用 n-gram 近似？因为 W3 还没引入 embedding 模型，
    先用零依赖方式讲清原理，W4 再换成真正的向量相似度。
    """
    # 按空行分段落，兼容无空行的文档（按句号分）
    paragraphs = re.split(r"\n\s*\n|(?<=。)\n", doc.text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]
    if not paragraphs:
        return []

    def ngram_set(s: str, n: int = 2) -> set:
        """中文字符 bigram 集合，作为文本的粗粒度语义指纹"""
        cleaned = re.sub(r"\s+", "", s)
        return {cleaned[i:i+n] for i in range(len(cleaned) - n + 1)}

    groups = []
    current = [paragraphs[0]]
    prev_grams = ngram_set(paragraphs[0])

    for para in paragraphs[1:]:
        cur_grams = ngram_set(para)
        # Jaccard 相似度：交集/并集
        union = prev_grams | cur_grams
        sim = len(prev_grams & cur_grams) / len(union) if union else 0
        if sim >= similarity_threshold:
            current.append(para)
        else:
            groups.append(current)
            current = [para]
        prev_grams = cur_grams
    groups.append(current)

    chunks = []
    for n, group in enumerate(groups):
        text = "\n".join(group)
        if text.strip():
            chunks.append(Chunk(
                text=text.strip(), chunk_id=f"{doc.source}-semantic-{n:03d}",
                source=doc.source, strategy="semantic",
                meta={"paragraph_count": len(group)},
            ))
    return chunks


# ============ 对比分析 ============
def analyze_chunks(chunks: List[Chunk], strategy: str) -> Dict:
    """统计切分质量指标"""
    if not chunks:
        return {"strategy": strategy, "count": 0}
    lengths = [len(c.text) for c in chunks]
    # 边界完整性：块是否以句号/换行等自然边界结尾
    natural_end = sum(1 for c in chunks if c.text.rstrip().endswith(("。", "！", "？", "）", "。\n")))
    return {
        "strategy": strategy,
        "count": len(chunks),
        "avg_len": round(sum(lengths) / len(lengths), 1),
        "min_len": min(lengths),
        "max_len": max(lengths),
        "natural_end_rate": round(natural_end / len(chunks) * 100, 1),
    }


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from document_loader import load_all

    docs_dir = Path(__file__).parent.parent / "docs"
    out_dir = Path(__file__).parent.parent / "output" / "chunks"
    out_dir.mkdir(parents=True, exist_ok=True)

    docs = load_all(docs_dir)
    all_results = []
    all_chunks = []

    print("\n=== 三种切分策略对比 ===")
    for doc in docs:
        print(f"\n--- 文档：{doc.source} ---")
        strategies = {
            "fixed": chunk_fixed(doc, size=100, overlap=20),
            "heading": chunk_by_heading(doc, max_size=300),
            "semantic": chunk_semantic(doc, similarity_threshold=0.15),
        }
        for name, chunks in strategies.items():
            stats = analyze_chunks(chunks, name)
            stats["source"] = doc.source
            all_results.append(stats)
            all_chunks.extend(chunks)
            print(f"  {name:9} 块数={stats['count']:3} 平均长={stats['avg_len']:6} "
                  f"长度范围={stats['min_len']}-{stats['max_len']:3} "
                  f"自然结尾率={stats['natural_end_rate']}%")
            # 保存每份文档每种策略的切分结果
            stem = Path(doc.source).stem
            with open(out_dir / f"{stem}_{name}.json", "w", encoding="utf-8") as f:
                json.dump([c.to_dict() for c in chunks], f, ensure_ascii=False, indent=2)

    # 汇总报告
    report = out_dir.parent / "chunking_report.json"
    with open(report, "w", encoding="utf-8") as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n总生成 {len(all_chunks)} 个 chunk，报告：{report}")

    # 展示一个关键对比：同一段内容在不同策略下长什么样
    print("\n=== 关键对比：售后规则手册的前3块 ===")
    sop_chunks = [c for c in all_chunks if c.source == "售后规则手册.txt"]
    for strategy in ["fixed", "heading", "semantic"]:
        sample = [c for c in sop_chunks if c.strategy == strategy][:3]
        print(f"\n【{strategy}】")
        for c in sample:
            preview = c.text.replace("\n", " ")[:90]
            print(f"  [{c.chunk_id}] {preview}")
