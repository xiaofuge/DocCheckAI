#!/usr/bin/env python3
"""
QAAI 快速启动脚本 - 同时启动前端和后端服务
"""
import os
import sys
import subprocess
import time
import threading
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv("config.env")

def print_status(service, status, url=None):
    """打印服务状态"""
    status_icon = "✅" if status == "success" else "❌" if status == "error" else "🚀"
    message = f"   {status_icon} {service}"
    if url:
        message += f" ({url})"
    print(message)

def start_backend_service():
    """启动后端服务"""
    print("🚀 启动后端服务...")
    try:
        # 添加后端目录到Python路径
        backend_dir = Path(__file__).parent / "backend"
        sys.path.insert(0, str(backend_dir))
        
        # 设置工作目录
        os.chdir(backend_dir)
        
        # 启动后端
        import uvicorn
        host = os.getenv("BACKEND_HOST", "0.0.0.0")
        port = int(os.getenv("BACKEND_PORT", "8000"))
        
        print_status("后端服务", "success", f"http://localhost:{port}")
        
        uvicorn.run(
            "app.main:app",
            host=host,
            port=port,
            reload=False,  # 生产模式下关闭自动重载
            log_level="info"
        )
    except Exception as e:
        print_status(f"后端服务启动失败: {e}", "error")

def start_frontend_service():
    """启动前端服务"""
    print("🚀 启动前端服务...")
    try:
        frontend_dir = Path(__file__).parent / "frontend"
        if not frontend_dir.exists():
            print_status("前端目录不存在", "error")
            return
        
        # 检查是否已安装依赖
        node_modules = frontend_dir / "node_modules"
        if not node_modules.exists():
            print("   📦 正在安装前端依赖...")
            subprocess.run(["npm", "install"], cwd=frontend_dir, check=True)
        
        # 启动前端开发服务器
        print_status("前端服务", "success", "http://localhost:3000")
        
        # 设置环境变量
        env = os.environ.copy()
        env["BROWSER"] = "none"  # 防止自动打开浏览器
        
        subprocess.run(["npm", "start"], cwd=frontend_dir, env=env)
    except subprocess.CalledProcessError as e:
        print_status(f"前端服务启动失败: {e}", "error")
    except Exception as e:
        print_status(f"前端服务启动异常: {e}", "error")

def main():
    """主函数"""
    print("=" * 50)
    print("🤖 QAAI 系统快速启动")
    print("=" * 50)
    
    # 检查关键环境变量
    if not os.getenv('OPENAI_API_KEY'):
        print("⚠️  警告：OPENAI_API_KEY 未设置，请检查 config.env 文件")
    
    try:
        # 使用线程同时启动前后端
        backend_thread = threading.Thread(target=start_backend_service, daemon=True)
        frontend_thread = threading.Thread(target=start_frontend_service, daemon=True)
        
        # 先启动后端
        backend_thread.start()
        time.sleep(3)  # 等待后端启动
        
        # 再启动前端
        frontend_thread.start()
        
        print("\n🎉 系统启动完成！")
        print("   📱 前端地址: http://localhost:3000")
        print("   🔧 后端API: http://localhost:8000")
        print("   📚 API文档: http://localhost:8000/docs")
        print("\n按 Ctrl+C 停止服务")
        
        # 等待线程结束
        backend_thread.join()
        frontend_thread.join()
        
    except KeyboardInterrupt:
        print("\n🛑 正在停止服务...")
        print("   ✅ 服务已停止")
    except Exception as e:
        print(f"\n❌ 启动过程中出现错误: {e}")

if __name__ == "__main__":
    main()




























