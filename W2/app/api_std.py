"""
W2 API 服务（标准库版，零依赖）
用 http.server 实现 REST API，演示 FDE 如何把数据能力包装成服务。

启动：python api_std.py
测试：另开终端运行 python test_api_std.py
"""
import json
import csv
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from datetime import datetime

DATA = Path(__file__).parent.parent / "data" / "clean_orders.csv"

# 加载 W1 清洗后的订单数据作为"模拟数据库"
orders = []
with open(DATA, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        row["amount"] = float(row["amount"])
        orders.append(row)
print(f"已加载 {len(orders)} 条订单")


class OrderHandler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        # GET /health —— 健康检查（生产环境必备）
        if parsed.path == "/health":
            return self._send(200, {"status": "ok", "orders": len(orders)})

        # GET /orders/{customer_id} —— 按客户查订单
        if parsed.path.startswith("/orders/"):
            cid = parsed.path.split("/")[2]
            result = [o for o in orders if o["customer_id"] == cid]
            if not result:
                return self._send(404, {"error": f"客户 {cid} 无订单"})
            total = round(sum(o["amount"] for o in result), 2)
            return self._send(200, {
                "customer_id": cid,
                "order_count": len(result),
                "total_amount": total,
                "orders": result[:20],
            })

        # GET /orders?min_amount=1000 —— 按金额筛选
        if parsed.path == "/orders":
            min_amt = float(params.get("min_amount", [0])[0])
            result = [o for o in orders if o["amount"] >= min_amt]
            return self._send(200, {
                "filter": f"amount >= {min_amt}",
                "count": len(result),
                "orders": result[:20],
            })

        self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        # 简化日志输出
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {fmt % args}")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), OrderHandler)
    print("API 服务启动：http://127.0.0.1:8000")
    print("  GET /health")
    print("  GET /orders/C001")
    print("  GET /orders?min_amount=1000")
    print("按 Ctrl+C 停止")
    server.serve_forever()
