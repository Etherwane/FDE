#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
W6 演示界面：零依赖 Web 服务（Python 标准库 http.server）
==============================================================
为什么先用标准库而不是 Streamlit？
 —— 延续 W2 的方法论：先理解 HTTP 原理，再看框架帮你省了什么。
    标准库版今天就能跑、零依赖，Streamlit 版（framework版）随后对照。

两个接口：
  GET  /              → 聊天界面（index.html）
  POST /api/ask       → 问题 → Agent 答案 + 决策链路
  GET  /api/capabilities → 能力清单
"""
import json
import sys
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

# 把 agent 目录加入路径
AGENT_DIR = Path(__file__).parent.parent / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))
from sop_agent import SOPAgent

# 全局单例：Agent 初始化要加载知识库+训练 LSA，只做一次
AGENT = None
HTML_FILE = Path(__file__).parent / "index.html"


def get_agent():
    global AGENT
    if AGENT is None:
        AGENT = SOPAgent()
    return AGENT


class Handler(BaseHTTPRequestHandler):
    def _json(self, data: dict, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            if not HTML_FILE.exists():
                self.send_error(404, "index.html 不存在")
                return
            body = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/api/capabilities":
            self._json(get_agent().capabilities())
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path != "/api/ask":
            self._json({"error": "not found"}, 404)
            return
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        question = payload.get("question", "").strip()
        if not question:
            self._json({"error": "问题不能为空"}, 400)
            return
        try:
            result = get_agent().ask(question)
            self._json(result)
        except Exception as e:
            self._json({"error": f"处理失败：{type(e).__name__}: {e}"}, 500)

    def log_message(self, fmt, *args):
        # 精简日志，避免刷屏
        print(f"  [HTTP] {self.command} {self.path}")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"正在加载 SOP 智能体（知识库+向量索引）…")
    get_agent()  # 预热，避免第一次请求卡顿
    print(f"✅ 演示界面已启动：http://127.0.0.1:{port}")
    print(f"   按 Ctrl+C 停止\n")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
