"""
测试 FastAPI 版服务（需先启动 uvicorn）
启动：python -m uvicorn main:app --host 127.0.0.1 --port 8001
测试：python test_api_fastapi.py
"""
import urllib.request
import urllib.error
import json

BASE = "http://127.0.0.1:8001"

def get(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))


cases = [
    ("/health", 200, "健康检查"),
    ("/orders/C001", 200, "查客户订单"),
    ("/orders?min_amount=1000", 200, "金额筛选"),
    ("/orders?min_amount=-5", 422, "参数校验（负数应被拒绝）"),
    ("/orders/C999", 404, "不存在的客户"),
]

print("=" * 60)
print("FastAPI 测试（含参数校验）")
print("=" * 60)

passed = 0
for path, expected, desc in cases:
    code, data = get(path)
    ok = "✅" if code == expected else "❌"
    if code == expected:
        passed += 1
    print(f"{ok} {desc:22} {path:30} 期望{expected} 实际{code}")

# 自动文档
try:
    with urllib.request.urlopen(BASE + "/docs", timeout=5) as r:
        docs_ok = r.status == 200
except Exception:
    docs_ok = False
print(f"{'✅' if docs_ok else '❌'} Swagger 自动文档        /docs                       {'可用' if docs_ok else '不可用'}")

print(f"\n通过 {passed}/{len(cases)} 个测试用例")
