#!/bin/bash
# Skill-Check 启动脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🛡️ Skill-Check - ClawHub Skill 安全扫描器"
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 需要 Python 3"
    exit 1
fi

# 显示帮助
show_help() {
    echo "用法：$0 <command> [options]"
    echo ""
    echo "命令:"
    echo "  scan <path>        扫描 Skill 目录"
    echo "  scan-clawhub <name> 扫描 ClawHub 安装的 Skill"
    echo "  install-deps       安装依赖"
    echo "  test              运行测试"
    echo ""
    echo "选项:"
    echo "  --report <format>  报告格式 (json/html)"
    echo "  --output <dir>     输出目录"
    echo "  --verbose          详细输出"
    echo ""
    echo "示例:"
    echo "  $0 scan ./my-skill"
    echo "  $0 scan-clawhub weather-skill"
    echo "  $0 scan ./my-skill --report html --output ./reports"
}

# 安装依赖
install_deps() {
    echo "📦 安装依赖..."
    pip3 install pyyaml
    echo "✅ 依赖安装完成"
}

# 运行测试
run_tests() {
    echo "🧪 运行测试..."
    python3 -m pytest tests/ -v
}

# 主逻辑
case "${1:-help}" in
    scan)
        if [[ -z "$2" ]]; then
            echo "❌ 请指定 Skill 路径"
            show_help
            exit 1
        fi
        echo "🔍 扫描 Skill: $2"
        python3 src/skill_checker.py scan "$2" "${@:3}"
        ;;
    scan-clawhub)
        if [[ -z "$2" ]]; then
            echo "❌ 请指定 Skill 名称"
            show_help
            exit 1
        fi
        echo "🔍 扫描 ClawHub Skill: $2"
        python3 src/skill_checker.py scan-clawhub "$2" "${@:3}"
        ;;
    install-deps)
        install_deps
        ;;
    test)
        run_tests
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "❌ 未知命令：$1"
        show_help
        exit 1
        ;;
esac
