#!/bin/bash
# 量化交易平台 - 一键启动脚本

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🚀 量化交易平台 - 启动中..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 安装后端依赖
echo "📦 安装后端依赖..."
cd "$PROJECT_DIR/backend"
pip install -r requirements.txt -q 2>/dev/null || pip install -r requirements.txt

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🔧 启动后端 (端口 8000)..."
cd "$PROJECT_DIR/backend"

# 启动后端
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
echo "后端 PID: $BACKEND_PID"

sleep 2

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🌐 启动前端..."
echo ""
echo "  📊 仪表板:    http://localhost:8080"
echo "  📚 API文档:   http://localhost:8080/docs"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ 服务已启动！"
echo "   按 Ctrl+C 停止所有服务"

# 启动前端（用 Python 简易服务器）
cd "$PROJECT_DIR/frontend"
python3 -m http.server 8080 &
FRONTEND_PID=$!
echo "前端 PID: $FRONTEND_PID"

# 等待 Ctrl+C
trap "echo ''; echo '🛑 正在停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo '✅ 已停止'; exit 0" INT TERM
wait
