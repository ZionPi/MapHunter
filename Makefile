.PHONY: help build up down logs clean enter

# 默认目标
help:
	@echo "MapHunter 管理命令:"
	@echo "  make build   - 构建 Docker 镜像"
	@echo "  make up      - 启动服务 (后台运行)"
	@echo "  make down    - 停止并移除容器"
	@echo "  make logs    - 查看实时日志"
	@echo "  make restart - 重启服务"
	@echo "  make clean   - 清理临时文件"
	@echo "  make enter   - 进入容器 Shell (调试用)"

build:
	docker compose build

up:
	@if [ ! -f .env ]; then \
		echo "错误: 未找到 .env 文件。请复制 .env.example 为 .env 并填入配置。"; \
		exit 1; \
	fi
	docker compose up -d
	@echo "MapHunter 已启动: http://localhost:8124"

down:
	docker compose down

logs:
	docker compose logs -f

restart: down up

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

enter:
	docker compose exec app /bin/bash