#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W3 文档读取器：把 PDF / Excel / TXT / MD 统一读成 Document 对象
FDE 核心认知：客户给的文档格式混乱，你的第一行代码必须是"统一入口"。
保留 source（来源文件）和 loc（定位信息）——这是回答可溯源的基础。

Document 数据结构：
  text     文档全文
  source   来源文件名
  type     文档类型
  meta     额外元数据（如 Excel 的工作表名）
"""
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Document:
    text: str
    source: str
    doc_type: str
    meta: Dict = field(default_factory=dict)

    def __repr__(self):
        return f"<Document {self.source} type={self.doc_type} len={len(self.text)}>"


def load_txt(path: Path) -> Document:
    """读纯文本/Markdown，标准库即可，utf-8-sig 兼容 BOM"""
    text = path.read_text(encoding="utf-8-sig")
    return Document(text=text, source=path.name, doc_type=path.suffix.lstrip("."))


def load_excel(path: Path) -> Document:
    """
    读 Excel：把每行拼成一句自然语言，保留表头作为语义线索。
    为什么拼成句子？因为向量检索对"满300减50"这样的完整语义更敏感，
    直接丢表格矩阵进去，检索效果会很差。
    """
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    lines = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        headers = [str(h) if h is not None else "" for h in rows[0]]
        for idx, row in enumerate(rows[1:], start=2):
            cells = [f"{h}={v}" for h, v in zip(headers, row) if v is not None]
            if cells:
                lines.append(f"[第{idx}行] " + "；".join(cells))
    return Document(
        text="\n".join(lines),
        source=path.name,
        doc_type="xlsx",
        meta={"sheets": wb.sheetnames},
    )


def load_csv(path: Path) -> Document:
    """CSV 兜底读取（openpyxl 缺失时的活动政策表）"""
    import csv
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return Document(text="", source=path.name, doc_type="csv")
    headers = rows[0]
    lines = []
    for idx, row in enumerate(rows[1:], start=2):
        cells = [f"{h}={v}" for h, v in zip(headers, row)]
        lines.append(f"[第{idx}行] " + "；".join(cells))
    return Document(text="\n".join(lines), source=path.name, doc_type="csv")


def load_pdf(path: Path) -> Document:
    """
    读 PDF：PyMuPDF 比 PyPDF2 快且对中文友好。
    未安装时抛出明确异常，由调用方降级处理。
    """
    try:
        import pymupdf  # PyMuPDF 2.x 推荐写法
    except ImportError:
        try:
            import fitz as pymupdf  # 兼容 PyMuPDF 1.x 旧版
        except ImportError as e:
            raise RuntimeError("需要 PyMuPDF：pip install pymupdf") from e
    doc = pymupdf.open(path)
    text = "\n".join(page.get_text() for page in doc)
    return Document(
        text=text,
        source=path.name,
        doc_type="pdf",
        meta={"pages": len(doc)},
    )


def load_document(path: Path) -> Document:
    """统一入口：按扩展名分发，调用方无需关心格式"""
    suffix = path.suffix.lower()
    loaders = {
        ".txt": load_txt,
        ".md": load_txt,
        ".xlsx": load_excel,
        ".xls": load_excel,
        ".csv": load_csv,
        ".pdf": load_pdf,
    }
    if suffix not in loaders:
        raise ValueError(f"不支持的格式：{suffix}")
    return loaders[suffix](path)


def load_all(docs_dir: Path) -> list:
    """批量加载目录下所有支持格式的文档"""
    supported = {".txt", ".md", ".xlsx", ".xls", ".csv", ".pdf"}
    docs = []
    for p in sorted(docs_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in supported:
            doc = load_document(p)
            docs.append(doc)
            print(f"  加载 {doc.source:20} type={doc.doc_type:5} len={len(doc.text):5} meta={doc.meta}")
    return docs


if __name__ == "__main__":
    docs_dir = Path(__file__).parent.parent / "docs"
    print("=== 文档加载测试 ===")
    docs = load_all(docs_dir)
    print(f"\n共加载 {len(docs)} 份文档")
    for d in docs:
        print(f"  {d}")
    # 打印第一份文档的前 200 字，验证读取正确
    if docs:
        print(f"\n=== 预览：{docs[0].source} 前200字 ===")
        print(docs[0].text[:200])
