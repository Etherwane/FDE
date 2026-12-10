# W2 Dockerfile —— 把 API 服务打包成容器
# FDE 必须会：客户的系统环境千奇百怪，容器是"一次构建、到处运行"的答案

# 阶段1：构建环境
FROM docker.m.daocloud.io/library/python:3.13-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 阶段2：运行环境（更小巧，不含构建工具）
FROM docker.m.daocloud.io/library/python:3.13-slim
WORKDIR /app

# 复制依赖（从 builder 阶段）
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn

# 复制代码和数据（W2 自包含，不依赖 W1 目录）
COPY app/main.py ./app/main.py
COPY data/clean_orders.csv ./data/clean_orders.csv

# 监听 8000 端口
EXPOSE 8000

# 健康检查指令（容器编排会定期调用）
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# 启动命令：绑定 0.0.0.0 才能在容器外访问
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
