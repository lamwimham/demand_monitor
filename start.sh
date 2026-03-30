#!/bin/bash
# 快速启动脚本

set -e

echo "🚀 需求监控系统 - 快速启动"
echo ""

# 检查 Python 版本
python_version=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✅ Python 版本：$python_version"

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔌 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖..."
pip install -q -r requirements.txt

# 创建必要目录
mkdir -p data logs

# 检查配置文件
if [ ! -f "config/config.yaml" ]; then
    echo "❌ 配置文件不存在，请检查 config/config.yaml"
    exit 1
fi

echo ""
echo "================================"
echo "选择启动模式:"
echo "  1. 运行一次采集 (--collect)"
echo "  2. 启动 Web Dashboard (--dashboard)"
echo "  3. 查看统计 (--stats)"
echo "  4. 查询信号 (--query)"
echo "  5. 导出数据 (--export)"
echo "  6. 完整模式 (采集 + Dashboard)"
echo "================================"
echo ""
read -p "请输入选项 (1-6): " choice

case $choice in
    1)
        echo "🔄 运行采集..."
        python src/main.py --collect
        ;;
    2)
        echo "🌐 启动 Dashboard..."
        python src/main.py --dashboard
        ;;
    3)
        echo "📊 查看统计..."
        python src/main.py --stats
        ;;
    4)
        read -p "最低分数 (默认 0): " min_score
        min_score=${min_score:-0}
        python src/main.py --query --min-score $min_score
        ;;
    5)
        read -p "导出格式 (json/csv): " format
        format=${format:-json}
        python src/main.py --export $format
        ;;
    6)
        echo "🔄 先运行采集..."
        python src/main.py --collect
        echo ""
        echo "🌐 启动 Dashboard..."
        python src/main.py --dashboard
        ;;
    *)
        echo "❌ 无效选项"
        exit 1
        ;;
esac

echo ""
echo "✅ 完成!"
