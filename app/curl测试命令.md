# curl 手动测试命令（无需写 Python 脚本）

启动 api_std.py 后，在另一个终端执行：

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/orders/C001
curl "http://127.0.0.1:8000/orders?min_amount=1000"
```
