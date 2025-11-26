# MapHunter (区域猎人)

![Status](https://img.shields.io/badge/status-active-success.svg)
![Python](https://img.shields.io/badge/python-3.10-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**MapHunter** 是一个基于 GIS 数据的可视化漫游与搜索工具。它采用了赛博朋克风格的 HUD 界面，旨在帮助用户快速检索、查看和分析行政区划数据。支持通过名称、行政代码 (Code) 或经纬度坐标进行精确猎取，并提供随机漫游与专注模式。

## ✨ 主要特性

- **多模态搜索**：支持输入 `行政区名称`、`行政代码 (Code)` 或 `经度,纬度` 进行搜索。
- **HUD 抬头显示**：实时显示当前区域的名称、代码、以及 Bounding Box (经纬度范围) 信息。
- **双向交互**：
  - 点击列表 -> 地图自动聚焦并高亮。
  - 点击地图区域 -> 列表自动滚动锁定并高亮。
- **专注模式 (Focus Mode)**：一键隐藏非选中的区域，仅展示当前目标，提供纯净的观测体验。
- **随机漫游 (RND)**：随机抽取数据库中的区域进行展示，适合探索性浏览。
- **历史记录**：自动记录最近的搜索关键词。
- **现代化架构**：基于 Docker 容器化部署，通过 Makefile 一键管理。

## 🛠 技术栈

- **后端**：Python (FastAPI), SQLAlchemy, GeoAlchemy2
- **数据库**：PostgreSQL + PostGIS (存储 GeoJSON 几何数据)
- **前端**：HTML5, TailwindCSS (样式), Alpine.js (交互逻辑), Leaflet (地图引擎)
- **运维**：Docker, Docker Compose, Make

## 🚀 快速开始

### 1. 环境准备

确保本地已安装 [Docker](https://www.docker.com/) 和 [Make](https://www.gnu.org/software/make/)。如果你在 Windows 上，推荐使用 WSL2。

### 2. 配置文件

复制示例配置文件并填写数据库信息：

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 PostGIS 数据库连接信息
# DB_HOST=...
# DB_USER=...
# ...
```

### 3. 启动服务

使用 Makefile 指令一键启动：

```bash
make up
```

服务启动后，访问浏览器：[http://localhost:8124](http://localhost:8124) (端口取决于 docker-compose.yml 配置)

### 4. 常用命令

```bash
make build    # 构建镜像
make logs     # 查看实时日志
make down     # 停止并移除容器
make restart  # 重启服务
make enter    # 进入容器终端调试
```

## 📂 数据说明

本项目依赖 PostgreSQL 中的某张表，表结构需要包含 `code`, `name`, `geojson` 等字段。请确保你的数据库中已导入相应的 GIS 数据。

## 📝 许可证

本项目采用 [MIT License](LICENSE) 开源许可证。
