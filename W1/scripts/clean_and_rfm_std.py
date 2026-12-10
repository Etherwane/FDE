"""
W1 兜底方案：纯标准库实现「清洗 + RFM」全流程。
不依赖 pandas —— 在任何 Python 环境都能跑通，保证 W1 目标达成。

与 clean_orders.py / rfm_analysis.py 逻辑完全等价，只是用 csv + statistics 手写。
等你装好 pandas，再对照 pandas 版学习「同样的逻辑用库怎么写」。

运行：python clean_and_rfm_std.py
"""
import csv
import statistics
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW = ROOT / "data" / "raw_orders.csv"
CLEAN_OUT = ROOT / "output" / "clean_orders.csv"
RFM_OUT = ROOT / "output" / "rfm_result.csv"
ANALYSIS_DATE = datetime(2026, 12, 10)

# ========== 第 1 步：加载 ==========
with open(RAW, encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
print(f"【1. 加载】原始 {len(rows)} 行")

# ========== 第 2 步：去重（按 order_id） ==========
seen, uniq = set(), []
for r in rows:
    if r["order_id"] not in seen:
        seen.add(r["order_id"])
        uniq.append(r)
print(f"【2. 去重】剩余 {len(uniq)} 行")

# ========== 第 3 步：字符串清洗 + 第 4 步：类型转换 ==========
def parse_amount(s):
    """去掉 ¥ 和千分位，转 float；空值/非法返回 None。"""
    s = (s or "").strip().replace("¥", "").replace(",", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None

def parse_date(s):
    """统一 YYYY/MM/DD -> YYYY-MM-DD，转 datetime；非法返回 None。"""
    s = (s or "").strip().replace("/", "-")
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        return None

clean = []
for r in uniq:
    rec = {k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()}
    rec["amount"] = parse_amount(r["amount"])
    rec["order_date"] = parse_date(r["order_date"])
    clean.append(rec)
print("【3-4. 清洗+转换】已完成")

# ========== 第 5 步：异常值处理（业务规则） ==========
valid = [
    r for r in clean
    if r["status"] in ("已完成", "已付款")
    and r["amount"] is not None and r["amount"] > 0
    and r["order_date"] is not None and r["order_date"] <= ANALYSIS_DATE
]
print(f"【5. 异常值】有效订单 {len(valid)} 行（剔除取消/退款/非正金额/非法日期）")

# ========== 第 6 步：缺失值处理 ==========
for r in valid:
    if not r["region"]:
        r["region"] = "未知"
valid = [r for r in valid if r["customer_id"] and r["amount"] and r["order_date"]]
print(f"【6. 缺失值】处理后 {len(valid)} 行")

# ========== 落盘：清洗后数据 ==========
CLEAN_OUT.parent.mkdir(parents=True, exist_ok=True)
with open(CLEAN_OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["order_id", "customer_id", "customer_name", "region", "order_date", "amount", "status", "channel"])
    for r in valid:
        w.writerow([
            r["order_id"], r["customer_id"], r["customer_name"], r["region"],
            r["order_date"].strftime("%Y-%m-%d"), f"{r['amount']:.2f}", r["status"], r["channel"]
        ])
print(f"【保存】清洗后数据 -> {CLEAN_OUT}")

# ========== 第 7 步：RFM 聚合 ==========
by_cust = defaultdict(list)
for r in valid:
    by_cust[r["customer_id"]].append(r)

rfm = []
for cid, orders in by_cust.items():
    recency = (ANALYSIS_DATE - max(o["order_date"] for o in orders)).days
    freq = len(orders)
    monetary = sum(o["amount"] for o in orders)
    rfm.append({
        "customer_id": cid,
        "region": orders[0]["region"],
        "recency_days": recency,
        "frequency": freq,
        "monetary": round(monetary, 2),
    })

# ========== 第 8 步：RFM 打分（分位数法，与 pandas qcut 等价） ==========
def quantile_scores(values, higher_is_better=True):
    """按分位数分 5 档，返回每个值对应的分数(1~5)。"""
    n = len(values)
    if n == 0:
        return []
    order = sorted(range(n), key=lambda i: values[i])
    scores = [0] * n
    for rank, idx in enumerate(order):
        bucket = min(rank * 5 // n, 4)   # 0~4 五档
        score = bucket + 1               # 1~5
        if not higher_is_better:
            score = 6 - score            # 倒序：值越小分越高
        scores[idx] = score
    return scores

recencies = [x["recency_days"] for x in rfm]
freqs = [x["frequency"] for x in rfm]
monetaries = [x["monetary"] for x in rfm]

r_scores = quantile_scores(recencies, higher_is_better=False)  # R 越小越好
f_scores = quantile_scores(freqs, higher_is_better=True)
m_scores = quantile_scores(monetaries, higher_is_better=True)

for i, x in enumerate(rfm):
    x["R_score"] = r_scores[i]
    x["F_score"] = f_scores[i]
    x["M_score"] = m_scores[i]
    x["RFM_total"] = r_scores[i] + f_scores[i] + m_scores[i]
    r, f, m = r_scores[i], f_scores[i], m_scores[i]
    if r >= 4 and f >= 4 and m >= 4:
        x["segment"] = "高价值客户"
    elif r >= 3 and f >= 3:
        x["segment"] = "潜力客户"
    elif r <= 2 and f >= 3:
        x["segment"] = "流失预警客户"
    else:
        x["segment"] = "需唤醒客户"

rfm.sort(key=lambda x: -x["RFM_total"])

# ========== 落盘：RFM 结果 ==========
with open(RFM_OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=[
        "customer_id", "region", "recency_days", "frequency", "monetary",
        "R_score", "F_score", "M_score", "RFM_total", "segment"
    ])
    w.writeheader()
    w.writerows(rfm)

print(f"\n【RFM 结果】-> {RFM_OUT}")
print(f"{'客户':<6}{'R天':<6}{'F次':<5}{'M金额':<10}{'总分':<5}{'分层'}")
print("-" * 50)
for x in rfm:
    print(f"{x['customer_id']:<6}{x['recency_days']:<6}{x['frequency']:<5}{x['monetary']:<10.2f}{x['RFM_total']:<5}{x['segment']}")

seg_count = defaultdict(int)
for x in rfm:
    seg_count[x["segment"]] += 1
print("\n【分层统计】")
for seg, cnt in sorted(seg_count.items(), key=lambda kv: -kv[1]):
    print(f"  {seg}: {cnt} 人")
print(f"\n总消费金额：{sum(x['monetary'] for x in rfm):,.2f} 元")
