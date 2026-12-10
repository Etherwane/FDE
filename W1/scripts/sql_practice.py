"""
W1 SQL 练习：5 道题，覆盖 SELECT / GROUP BY / JOIN / 窗口函数 / CTE。
用 Python 标准库 sqlite3 直接跑，无需安装任何依赖。
运行：python sql_practice.py
"""
import csv
import sqlite3
from pathlib import Path

CSV_PATH = Path(__file__).parent.parent / "data" / "raw_orders.csv"

# 读 CSV 建内存数据库
conn = sqlite3.connect(":memory:")
conn.row_factory = sqlite3.Row
cur = conn.cursor()
cur.execute("""
CREATE TABLE orders (
    order_id TEXT, customer_id TEXT, customer_name TEXT,
    region TEXT, order_date TEXT, amount TEXT, status TEXT, channel TEXT
)
""")

with open(CSV_PATH, encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    cur.executemany(
        "INSERT INTO orders VALUES (:order_id,:customer_id,:customer_name,"
        ":region,:order_date,:amount,:status,:channel)",
        reader,
    )
conn.commit()

# 清洗：amount 去掉 ¥ 和千分位，空值当 0；日期统一成 YYYY-MM-DD
cur.execute("""
UPDATE orders SET
  amount = CASE
    WHEN amount IS NULL OR amount = '' THEN '0'
    ELSE REPLACE(REPLACE(amount, '¥', ''), ',', '')
  END,
  order_date = REPLACE(order_date, '/', '-')
""")
conn.commit()


def run(title, sql):
    print(f"\n{'='*60}\n{title}\n{'-'*60}")
    try:
        rows = cur.execute(sql).fetchall()
        if not rows:
            print("(无结果)")
            return
        headers = rows[0].keys()
        print(" | ".join(f"{h:<12}" for h in headers))
        print("-" * 60)
        for r in rows[:12]:
            print(" | ".join(f"{str(r[h]):<12}" for h in headers))
        if len(rows) > 12:
            print(f"... 共 {len(rows)} 行，仅显示前 12 行")
    except Exception as e:
        print(f"SQL 错误：{e}")


# ---------- 题1：基础筛选 SELECT + WHERE ----------
run("【题1】查已完成订单中金额 > 1000 的订单（SELECT + WHERE）", """
SELECT order_id, customer_name, order_date, CAST(amount AS REAL) AS amt, status
FROM orders
WHERE TRIM(status) = '已完成' AND CAST(amount AS REAL) > 1000
ORDER BY amt DESC
""")

# ---------- 题2：分组聚合 GROUP BY + HAVING ----------
run("【题2】每个客户的订单数和总消费，只看 ≥3 单的（GROUP BY + HAVING）", """
SELECT customer_id, customer_name,
       COUNT(*) AS order_cnt,
       ROUND(SUM(CAST(amount AS REAL)), 2) AS total_amt
FROM orders
WHERE TRIM(status) IN ('已完成', '已付款')
GROUP BY customer_id, customer_name
HAVING COUNT(*) >= 3
ORDER BY total_amt DESC
""")

# ---------- 题3：多表 JOIN ----------
run("【题3】订单表 JOIN 区域维表，统计各区域消费（JOIN）", """
WITH region_dim AS (
    SELECT 'C001' AS cid, '华东' AS rg UNION ALL SELECT 'C002','华南'
    UNION ALL SELECT 'C003','华北' UNION ALL SELECT 'C004','华东'
    UNION ALL SELECT 'C005','西南' UNION ALL SELECT 'C006','华中'
    UNION ALL SELECT 'C007','东北' UNION ALL SELECT 'C008','华南'
    UNION ALL SELECT 'C009','华东' UNION ALL SELECT 'C010','华北'
    UNION ALL SELECT 'C011','西南' UNION ALL SELECT 'C012','华中'
)
SELECT d.rg AS region, COUNT(o.order_id) AS orders,
       ROUND(SUM(CAST(o.amount AS REAL)), 2) AS total_amt
FROM orders o
JOIN region_dim d ON o.customer_id = d.cid
WHERE CAST(o.amount AS REAL) > 0
GROUP BY d.rg
ORDER BY total_amt DESC
""")

# ---------- 题4：窗口函数 ROW_NUMBER / RANK ----------
run("【题4】每个客户金额最高的那笔订单（窗口函数 ROW_NUMBER）", """
SELECT customer_id, order_id, amt, rn FROM (
    SELECT customer_id, order_id,
           CAST(amount AS REAL) AS amt,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY CAST(amount AS REAL) DESC) AS rn
    FROM orders
    WHERE CAST(amount AS REAL) > 0
) WHERE rn = 1
ORDER BY amt DESC
""")

# ---------- 题5：CTE 做 RFM 分层 ----------
run("【题5】RFM 客户分层（CTE + CASE WHEN）", """
WITH base AS (
    SELECT customer_id,
           JULIANDAY('2026-12-10') - JULIANDAY(MAX(order_date)) AS recency_days,
           COUNT(*) AS frequency,
           SUM(CAST(amount AS REAL)) AS monetary
    FROM orders
    WHERE CAST(amount AS REAL) > 0 AND TRIM(status) IN ('已完成','已付款')
    GROUP BY customer_id
),
scored AS (
    SELECT customer_id,
           ROUND(recency_days,1) AS R_days, frequency AS F,
           ROUND(monetary,2) AS M,
           CASE WHEN recency_days <= 30 THEN 5 WHEN recency_days <= 60 THEN 4
                WHEN recency_days <= 90 THEN 3 WHEN recency_days <= 120 THEN 2 ELSE 1 END AS R_score,
           CASE WHEN frequency >= 8 THEN 5 WHEN frequency >= 6 THEN 4
                WHEN frequency >= 4 THEN 3 WHEN frequency >= 2 THEN 2 ELSE 1 END AS F_score,
           CASE WHEN monetary >= 8000 THEN 5 WHEN monetary >= 5000 THEN 4
                WHEN monetary >= 3000 THEN 3 WHEN monetary >= 1000 THEN 2 ELSE 1 END AS M_score
    FROM base
)
SELECT customer_id, R_days, F, M, R_score, F_score, M_score,
       (R_score + F_score + M_score) AS total_score,
       CASE WHEN (R_score+F_score+M_score) >= 11 THEN '高价值客户'
            WHEN (R_score+F_score+M_score) >= 7 THEN '潜力客户'
            ELSE '需唤醒客户' END AS segment
FROM scored
ORDER BY total_score DESC
""")

conn.close()
print(f"\n{'='*60}\n全部完成。数据来源：{CSV_PATH.name}\n")
