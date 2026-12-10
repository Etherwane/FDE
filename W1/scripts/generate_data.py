"""
生成模拟电商订单数据（故意混入脏数据，供 W1 清洗练习使用）。
只依赖 Python 标准库，无需 pandas。
运行：python generate_data.py
"""
import csv
import random
from datetime import datetime, timedelta

random.seed(42)
BASE = datetime(2026, 12, 10)  # 分析基准日

# 客户池
CUSTOMERS = [
    ("C001", "张伟", "华东"), ("C002", "李娜", "华南"),
    ("C003", "王强", "华北"), ("C004", "刘敏", "华东"),
    ("C005", "陈静", "西南"), ("C006", "杨洋", "华中"),
    ("C007", "赵磊", "东北"), ("C008", "黄丽", "华南"),
    ("C009", "周杰", "华东"), ("C010", "吴芳", "华北"),
    ("C011", "徐涛", "西南"), ("C012", "孙艳", "华中"),
]

STATUS = ["已完成", "已完成", "已完成", "已付款", "已取消", "退款"]
CHANNELS = ["淘宝", "京东", "抖音", "小程序"]

rows = []
order_id = 10000
for cid, name, region in CUSTOMERS:
    # 每个客户 1~12 笔订单
    for _ in range(random.randint(1, 12)):
        order_id += 1
        days_ago = random.randint(0, 180)
        order_date = BASE - timedelta(days=days_ago)
        amount = round(random.uniform(20, 2000), 2)
        rows.append({
            "order_id": f"O{order_id}",
            "customer_id": cid,
            "customer_name": name,
            "region": region,
            "order_date": order_date.strftime("%Y-%m-%d"),
            "amount": f"{amount:.2f}",
            "status": random.choice(STATUS),
            "channel": random.choice(CHANNELS),
        })

# ---------- 故意注入脏数据 ----------
# 1. 日期格式混乱：前 5 行改成 YYYY/MM/DD
for r in rows[:5]:
    r["order_date"] = r["order_date"].replace("-", "/")

# 2. 金额混入千分位和货币符号：第 6~10 行
for r in rows[5:10]:
    r["amount"] = "¥" + f"{float(r['amount']):,.2f}"

# 3. 空值：第 11 行金额为空，第 12 行地区为空
rows[10]["amount"] = ""
rows[11]["region"] = ""

# 4. 重复行：复制第 1 行
rows.append(dict(rows[0]))

# 5. 异常金额：一笔负数、一笔 0
rows.append({**dict(rows[20]), "order_id": "O99998", "amount": "-100.00"})
rows.append({**dict(rows[21]), "order_id": "O99999", "amount": "0.00"})

# 6. 客户名带空格
rows[15]["customer_name"] = "  李娜  "

# 7. 状态里的空格/不一致
rows[18]["status"] = " 已完成 "

# 打乱顺序
random.shuffle(rows)

# 写出 CSV（utf-8-sig 便于 Excel 打开不乱码）
out_path = "../data/raw_orders.csv"
with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)

print(f"已生成 {len(rows)} 行脏数据 -> {out_path}")
print("脏数据类型：日期格式混乱 / 金额含符号千分位 / 空值 / 重复行 / 异常金额 / 首尾空格")
