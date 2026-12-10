"""
W1 RFM 分析脚本（pandas 版）
基于清洗后的数据，计算每个客户的 R/F/M 三项得分并分层。

RFM 模型：
  R (Recency)  最近一次消费距今的天数 —— 越小越好
  F (Frequency) 消费频次 —— 越大越好
  M (Monetary)  消费金额 —— 越大越好

运行：python rfm_analysis.py
"""
import pandas as pd
from pathlib import Path

CLEAN = Path(__file__).parent.parent / "output" / "clean_orders.csv"
OUT = Path(__file__).parent.parent / "output" / "rfm_result.csv"
ANALYSIS_DATE = pd.Timestamp("2026-12-10")

df = pd.read_csv(CLEAN, encoding="utf-8-sig", parse_dates=["order_date"])

# ---- 第 1 步：聚合出每个客户的 R / F / M 原始值 ----
# 用 agg 一次算完，比三次 groupby 更高效
rfm = df.groupby("customer_id").agg(
    last_order=("order_date", "max"),   # 最后一次下单日期
    frequency=("order_id", "count"),    # 订单数
    monetary=("amount", "sum"),         # 总金额
    region=("region", "first"),         # 区域（取第一个即可）
).reset_index()

rfm["recency_days"] = (ANALYSIS_DATE - rfm["last_order"]).dt.days
print("【R/F/M 原始值】")
print(rfm[["customer_id", "recency_days", "frequency", "monetary"]].head().to_string())

# ---- 第 2 步：打分（1~5 分） ----
# 用 qcut 按分位数切分，让每个分档人数均匀；R 越小分越高，所以倒序打分
# duplicates='drop' 防止分位数重复导致报错
rfm["R_score"] = pd.qcut(rfm["recency_days"], 5, labels=[5, 4, 3, 2, 1], duplicates="drop").astype(int)
rfm["F_score"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5], duplicates="drop").astype(int)
rfm["M_score"] = pd.qcut(rfm["monetary"], 5, labels=[1, 2, 3, 4, 5], duplicates="drop").astype(int)

# ---- 第 3 步：合成总分与分层 ----
rfm["RFM_total"] = rfm["R_score"] + rfm["F_score"] + rfm["M_score"]

def segment(row):
    """业务化分层：高价值 / 潜力 / 需唤醒。可根据业务调整阈值。"""
    if row["R_score"] >= 4 and row["F_score"] >= 4 and row["M_score"] >= 4:
        return "高价值客户"
    if row["R_score"] >= 3 and row["F_score"] >= 3:
        return "潜力客户"
    if row["R_score"] <= 2 and row["F_score"] >= 3:
        return "流失预警客户"
    return "需唤醒客户"

rfm["segment"] = rfm.apply(segment, axis=1)

# ---- 第 4 步：输出 ----
result = rfm[[
    "customer_id", "region", "recency_days", "frequency", "monetary",
    "R_score", "F_score", "M_score", "RFM_total", "segment"
]].sort_values("RFM_total", ascending=False)

result.to_csv(OUT, index=False, encoding="utf-8-sig")

print("\n【RFM 分层结果】")
print(result.to_string(index=False))
print("\n【各层客户数】")
print(result["segment"].value_counts().to_string())
print(f"\n结果已保存 -> {OUT}")
