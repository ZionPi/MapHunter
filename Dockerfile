# 修改这里：使用 python:3.10-slim (这是存在的官方镜像)
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量 (防止生成 pyc 文件，设置无缓冲输出)
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 替换 Debian 源为阿里云 (加快 apt 安装速度)
# 注意：slim 镜像目前通常基于 debian 12 (bookworm)，使用 debian.org 的源
# 这里使用 sed 替换为阿里云镜像
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list

# 安装系统依赖 (编译 psycopg2 需要 libpq-dev 和 gcc)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# 单独复制 requirements.txt 以利用 Docker 缓存
COPY requirements.txt .

# 使用清华源安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 复制应用代码
COPY ./app /app/app

# 暴露端口
EXPOSE 80

# 启动命令
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]