#!/usr/bin/env python3
"""
QAAI 智能产品说明书法规合规检查系统 - 主入口
"""
import os
import sys
import argparse
import subprocess
import time
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv("config.env")

def print_banner():
    """打印欢迎横幅"""
    print("=" * 60)
    print("🤖 QAAI - 智能产品说明书法规合规检查系统")
    print("   基于RAG技术的AI合规检查平台")
    print("   Version: 2.0.0")
    print("=" * 60)

def check_environment():
    """检查环境变量配置"""
    print("\n📋 检查环境配置...")
    
    required_vars = {
        'OPENAI_API_KEY': '🔑 OpenAI API密钥',
        'OPENAI_BASE_URL': '🌐 OpenAI API基础URL',
        'OPENAI_MODEL': '🤖 OpenAI模型',
        'EMBEDDING_MODEL': '📊 嵌入模型',
        'QDRANT_URL': '🗄️ Qdrant向量数据库URL'
    }
    
    missing_vars = []
    for var, desc in required_vars.items():
        value = os.getenv(var)
        if value:
            print(f"   ✅ {desc}: {'*' * (len(value) - 8) + value[-8:] if len(value) > 8 else '已设置'}")
        else:
            print(f"   ❌ {desc}: 未设置")
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  警告：缺少必要的环境变量：{', '.join(missing_vars)}")
        print("   请检查 config.env 文件并设置相应的值")
        return False
    
    print("   ✅ 环境配置检查通过！")
    return True

def install_dependencies():
    """安装项目依赖"""
    print("\n📦 安装项目依赖...")
    
    # 安装后端依赖
    print("   正在安装后端依赖...")
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], 
                      check=True, capture_output=True)
        print("   ✅ 后端依赖安装完成")
    except subprocess.CalledProcessError as e:
        print(f"   ❌ 后端依赖安装失败: {e}")
        return False
    
    # 安装前端依赖
    print("   正在安装前端依赖...")
    frontend_dir = Path("frontend")
    if frontend_dir.exists():
        try:
            subprocess.run(["npm", "install"], cwd=frontend_dir, check=True, capture_output=True)
            print("   ✅ 前端依赖安装完成")
        except subprocess.CalledProcessError as e:
            print(f"   ❌ 前端依赖安装失败: {e}")
            return False
    else:
        print("   ⚠️  前端目录不存在，跳过前端依赖安装")
    
    return True

def start_backend():
    """启动后端服务"""
    print("\n🚀 启动后端服务...")
    backend_script = Path("start_backend.py")
    if backend_script.exists():
        return subprocess.Popen([sys.executable, str(backend_script)])
    else:
        print("   ❌ 后端启动脚本不存在")
        return None

def start_frontend():
    """启动前端服务"""
    print("🚀 启动前端服务...")
    frontend_script = Path("start_frontend.sh")
    if frontend_script.exists():
        return subprocess.Popen(["bash", str(frontend_script)])
    else:
        print("   ❌ 前端启动脚本不存在")
        return None

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='QAAI系统启动器')
    parser.add_argument('--backend-only', action='store_true', help='仅启动后端服务')
    parser.add_argument('--frontend-only', action='store_true', help='仅启动前端服务')
    parser.add_argument('--install', action='store_true', help='安装依赖后启动')
    parser.add_argument('--check-env', action='store_true', help='仅检查环境配置')
    
    args = parser.parse_args()
    
    print_banner()
    
    # 仅检查环境
    if args.check_env:
        check_environment()
        return
    
    # 检查环境配置
    if not check_environment():
        print("\n❌ 环境配置检查失败，请修复后重试")
        return
    
    # 安装依赖
    if args.install:
        if not install_dependencies():
            print("\n❌ 依赖安装失败，请手动安装")
            return
    
    processes = []
    
    try:
        # 启动服务
        if args.backend_only:
            backend_process = start_backend()
            if backend_process:
                processes.append(backend_process)
                print("   ✅ 后端服务启动成功 (http://localhost:8000)")
        elif args.frontend_only:
            frontend_process = start_frontend()
            if frontend_process:
                processes.append(frontend_process)
                print("   ✅ 前端服务启动成功 (http://localhost:3000)")
        else:
            # 启动后端
            backend_process = start_backend()
            if backend_process:
                processes.append(backend_process)
                print("   ✅ 后端服务启动成功 (http://localhost:8000)")
                time.sleep(3)  # 等待后端启动
            
            # 启动前端
            frontend_process = start_frontend()
            if frontend_process:
                processes.append(frontend_process)
                print("   ✅ 前端服务启动成功 (http://localhost:3000)")
        
        if processes:
            print("\n🎉 系统启动完成！")
            print("   📱 前端访问地址: http://localhost:3000")
            print("   🔧 后端API地址: http://localhost:8000")
            print("   📚 API文档地址: http://localhost:8000/docs")
            print("\n按 Ctrl+C 停止所有服务")
            
            # 等待用户中断
            try:
                for process in processes:
                    process.wait()
            except KeyboardInterrupt:
                print("\n🛑 正在停止服务...")
                for process in processes:
                    process.terminate()
                print("   ✅ 所有服务已停止")
        else:
            print("\n❌ 没有成功启动任何服务")
    
    except Exception as e:
        print(f"\n❌ 启动过程中出现错误: {e}")
        for process in processes:
            try:
                process.terminate()
            except:
                pass

if __name__ == "__main__":
    main()

















