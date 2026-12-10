"""
测试 api_std.py 的三个接口（标准库版，零依赖）
先启动 api_std.py，再运行本脚本。
运行：python test_api_std.py
"""
import urllib.request
import json

BASE = "http://127.0.0.1:8000"

def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

print("=" * 60)
print("API 测试（标准库版）")
print("=" * 60)

cases = [
    ("/health", "健康检查"),
    ("/orders/C001", "查客户 C001 的订单"),
    ("/orders?min_amount=1000", "查金额 >=1000 的订单"),
    ("/orders/C999", "查不存在的客户（应返回404）"),
]

for path, desc in cases:
    print(f"\n【{desc}】GET {path}")
    code, data = get(path)
    print(f"状态码：{code}")
    # 只打印摘要，避免刷屏
    if "orders" in data and isinstance(data["orders"], list):
        summary = {k: v for k, v in data.items() if k != "orders"}
        summary["orders"] = f"... {len(data['orders'])} 条（仅显示前1条）"
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        if data["orders"]:
            print("首条订单：", json.dumps(data["orders"][0], ensure_ascii=False))
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))

print("\n" + "=" * 60)
print("测试完成")
