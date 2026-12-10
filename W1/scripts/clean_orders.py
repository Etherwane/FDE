"""
W1 电商数据清洗脚本（pandas 版）
把 raw_orders.csv 里的脏数据清洗成规范数据，供 RFM 分析使用。

清洗七步法：
1. 加载与概览   2. 去重         3. 字符串清洗   4. 类型转换
5. 异常值处理   6. 缺失值处理   7. 落盘保存

运行：python clean_orders.py
"""
import pandas as pd
from pathlib import Path

DATA = Path(__file__).parent.parent / "data" / "raw_orders.csv"
OUT = Path(__file__).parent.parent / "output" / "clean_orders.csv"
ANALYSIS_DATE = pd.Timestamp("2026-12-10")  # 分析基准日

# ========== 第 1 步：加载与概览 ==========
# utf-8-sig 去掉 BOM 头；dtype=str 先全读成字符串，避免 pandas 自动推断把脏值变 NaN
df = pd.read_csv(DATA, encoding="utf-8-sig", dtype=str)
print("【1. 加载】原始数据形状：", df.shape)
print(df.dtypes.to_string())
print("\n前 5 行：")
print(df.head().to_string())

# ========== 第 2 步：去重 ==========
# 完全重复的行直接删。订单业务里 order_id 也应唯一，这里双保险
before = len(df)
df = df.drop_duplicates()
df = df.drop_duplicates(subset=["order_id"], keep="first")
print(f"\n【2. 去重】删除 {before - len(df)} 行重复数据，剩余 {len(df)} 行")

# ========== 第 3 步：字符串清洗（去首尾空格） ==========
# 脏数据里 ' 已完成 '、'  李娜  ' 这类首尾空格会导致分组时被当成两类
for col in ["customer_name", "region", "status", "channel", "order_id", "customer_id"]:
    df[col] = df[col].str.strip()
df["status"] = df["status"].replace({"已完成": "已完成", "已付款": "已付款"})
print("【3. 字符串清洗】已去除所有文本字段首尾空格")

# ========== 第 4 步：类型转换 ==========
# 金额：去掉 ¥ 和千分位逗号，转 float；无法解析的强制变 NaN
df["amount"] = (
    df["amount"]
    .str.replace("¥", "", regex=False)
    .str.replace(",", "", regex=False)
    .str.strip()
)
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")

# 日期：统一成 YYYY-MM-DD 再转 datetime；errors='coerce' 把非法日期变 NaN
df["order_date"] = df["order_date"].str.replace("/", "-", regex=False)
df["order_date"] = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
print(f"\n【4. 类型转换】amount 类型={df['amount'].dtype}, order_date 类型={df['order_date'].dtype}")

# ========== 第 5 步：异常值处理 ==========
# 业务规则：已取消/退款不算有效成交；金额必须 > 0；日期不能晚于分析基准日
before = len(df)
df = df[df["status"].isin(["已完成", "已付款"])]      # 只留有效成交
df = df[df["amount"] > 0]                              # 剔除负数、0、空
df = df[df["order_date"] <= ANALYSIS_DATE]            # 剔除未来日期
df = df[df["order_date"].notna()]                      # 剔除非法日期
print(f"【5. 异常值】剔除 {before - len(df)} 行（取消/退款/非正金额/非法日期），剩余 {len(df)} 行")

# ========== 第 6 步：缺失值处理 ==========
# region 空值填 '未知'（分类字段）；其余关键字段仍为空则删除
df["region"] = df["region"].fillna("未知")
before = len(df)
df = df.dropna(subset=["customer_id", "amount", "order_date"])
print(f"【6. 缺失值】region 空值填'未知'；删除关键字段缺失 {before - len(df)} 行")

# ========== 第 7 步：落盘保存 ==========
df = df.reset_index(drop=True)
OUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT, index=False, encoding="utf-8-sig")

print(f"\n【7. 保存】清洗后 {len(df)} 行 -> {OUT}")
print("\n清洗后数据概览：")
print(df.head(8).to_string())
print("\n各字段缺失情况：")
print(df.isna().sum().to_string())
print(f"\n总消费金额：{df['amount'].sum():,.2f} 元")
