"""
W2 API 服务（FastAPI 版）—— FDE 作品集里的"生产级"版本
把 W1 清洗后的订单数据包装成 REST API，演示 FDE 如何把能力交付给客户系统。

启动：uvicorn main:app --host 0.0.0.0 --port 8000
文档：http://127.0.0.1:8000/docs （FastAPI 自动生成 Swagger 文档，客户最爱的交付物）
"""
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "data" / "clean_orders.csv"

orders = []
with open(DATA, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        row["amount"] = float(row["amount"])
        orders.append(row)

app = FastAPI(title="电商订单查询 API", version="1.0")


class Order(BaseModel):
    order_id: str
    customer_id: str
    customer_name: str
    region: str
    order_date: str
    amount: float
    status: str
    channel: str


class CustomerSummary(BaseModel):
    customer_id: str
    order_count: int
    total_amount: float
    orders: list[Order]


@app.get("/health")
def health():
    """健康检查 —— 容器编排和监控探针的标准接口"""
    return {"status": "ok", "orders": len(orders)}


@app.get("/orders/{customer_id}", response_model=CustomerSummary)
def get_customer_orders(customer_id: str):
    """按客户查订单 —— 演示路径参数与类型校验"""
    result = [o for o in orders if o["customer_id"] == customer_id]
    if not result:
        raise HTTPException(status_code=404, detail=f"客户 {customer_id} 无订单")
    return {
        "customer_id": customer_id,
        "order_count": len(result),
        "total_amount": round(sum(o["amount"] for o in result), 2),
        "orders": result[:20],
    }


@app.get("/orders")
def filter_orders(min_amount: float = Query(0, ge=0, description="最小订单金额")):
    """按金额筛选 —— 演示查询参数与自动校验（ge=0 拒绝负数）"""
    result = [o for o in orders if o["amount"] >= min_amount]
    return {"filter": f"amount >= {min_amount}", "count": len(result), "orders": result[:20]}
