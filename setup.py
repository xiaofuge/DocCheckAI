#!/usr/bin/env python3
"""
QAAI 系统安装脚本 - 自动安装所有依赖和初始化环境
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

def print_step(step, description):
    """打印安装步骤"""
    print(f"\n📦 步骤 {step}: {description}")
    print("-" * 50)

def check_requirements():
    """检查系统要求"""
    print_step(1, "检查系统要求")
    
    # 检查Python版本
    python_version = sys.version_info
    print(f"   🐍 Python版本: {python_version.major}.{python_version.minor}.{python_version.micro}")
    if python_version < (3, 8):
        print("   ❌ Python版本过低，需要3.8+")
        return False
    else:
        print("   ✅ Python版本符合要求")
    
    # 检查pip
    try:
        subprocess.run([sys.executable, "-m", "pip", "--version"], 
                      check=True, capture_output=True)
        print("   ✅ pip 已安装")
    except subprocess.CalledProcessError:
        print("   ❌ pip 未安装或不可用")
        return False
    
    # 检查Node.js
    try:
        result = subprocess.run(["node", "--version"], 
                              check=True, capture_output=True, text=True)
        node_version = result.stdout.strip()
        print(f"   🟢 Node.js版本: {node_version}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("   ⚠️  Node.js 未安装，前端功能将不可用")
        print("   💡 请访问 https://nodejs.org 安装Node.js")
    
    # 检查npm
    try:
        result = subprocess.run(["npm", "--version"], 
                              check=True, capture_output=True, text=True)
        npm_version = result.stdout.strip()
        print(f"   📦 npm版本: {npm_version}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("   ⚠️  npm 未安装")
    
    return True

def setup_environment():
    """设置环境配置"""
    print_step(2, "设置环境配置")
    
    config_env = Path("config.env")
    dot_env = Path(".env")
    
    if config_env.exists():
        if not dot_env.exists():
            shutil.copy(config_env, dot_env)
            print("   ✅ 已创建 .env 文件")
        else:
            print("   ℹ️  .env 文件已存在，跳过创建")
    else:
        print("   ⚠️  config.env 文件不存在")
        # 创建基本的配置文件
        basic_config = """# QAAI 系统配置文件
# OpenAI配置
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-3.5-turbo

# 嵌入模型配置
EMBEDDING_BINDING=openai
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIM=1536

# 向量数据库配置
QDRANT_URL=http://localhost:6333

# 服务器配置
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
FRONTEND_URL=http://localhost:3000

# 调试模式
DEBUG=True
"""
        with open(dot_env, 'w', encoding='utf-8') as f:
            f.write(basic_config)
        print("   ✅ 已创建基本的 .env 配置文件")
        print("   ⚠️  请编辑 .env 文件，设置你的 OpenAI API Key")

def install_backend_dependencies():
    """安装后端依赖"""
    print_step(3, "安装后端依赖")
    
    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print("   ❌ requirements.txt 文件不存在")
        return False
    
    try:
        print("   📥 正在安装Python包...")
        subprocess.run([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt", "--upgrade"
        ], check=True)
        print("   ✅ 后端依赖安装完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ 后端依赖安装失败: {e}")
        return False

def install_frontend_dependencies():
    """安装前端依赖"""
    print_step(4, "安装前端依赖")
    
    frontend_dir = Path("frontend")
    if not frontend_dir.exists():
        print("   ⚠️  前端目录不存在，跳过前端依赖安装")
        return True
    
    package_json = frontend_dir / "package.json"
    if not package_json.exists():
        print("   ❌ package.json 文件不存在")
        return False
    
    try:
        print("   📥 正在安装npm包...")
        subprocess.run(["npm", "install"], cwd=frontend_dir, check=True)
        print("   ✅ 前端依赖安装完成")
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ 前端依赖安装失败: {e}")
        return False
    except FileNotFoundError:
        print("   ⚠️  npm 命令不存在，跳过前端依赖安装")
        return True

def create_directories():
    """创建必要的目录"""
    print_step(5, "创建项目目录")
    
    directories = [
        "data/uploads",
        "data/regulations", 
        "data/samples",
        "backend/logs",
        "vector_db"
    ]
    
    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            print(f"   ✅ 已创建目录: {directory}")
        else:
            print(f"   ℹ️  目录已存在: {directory}")

def run_initial_setup():
    """运行初始化设置"""
    print_step(6, "初始化数据库")
    
    try:
        # 检查是否可以导入后端模块
        sys.path.insert(0, str(Path("backend")))
        from app.database.connection import create_tables
        
        print("   🗄️  正在创建数据库表...")
        create_tables()
        print("   ✅ 数据库初始化完成")
        return True
    except Exception as e:
        print(f"   ⚠️  数据库初始化失败: {e}")
        print("   💡 可以稍后运行系统时自动创建")
        return True

def main():
    """主安装函数"""
    print("=" * 60)
    print("🤖 QAAI 系统安装向导")
    print("   智能产品说明书法规合规检查系统")
    print("=" * 60)
    
    # 检查系统要求
    if not check_requirements():
        print("\n❌ 系统要求检查失败，请解决上述问题后重试")
        return
    
    # 设置环境
    setup_environment()
    
    # 安装后端依赖
    if not install_backend_dependencies():
        print("\n❌ 后端依赖安装失败")
        return
    
    # 安装前端依赖
    if not install_frontend_dependencies():
        print("\n⚠️  前端依赖安装有问题，但可以继续")
    
    # 创建目录
    create_directories()
    
    # 初始化设置
    run_initial_setup()
    
    print("\n🎉 安装完成！")
    print("\n📋 接下来的步骤：")
    print("   1. 编辑 .env 文件，设置你的 OpenAI API Key")
    print("   2. 运行 'python main.py' 启动完整系统")
    print("   3. 或运行 'python start.py' 快速启动")
    print("   4. 访问 http://localhost:3000 使用系统")
    print("\n📚 更多信息请查看 README.md")

if __name__ == "__main__":
    main()




























