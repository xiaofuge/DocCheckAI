#!/usr/bin/env python3
"""
启动后端服务的脚本
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv("config.env")  # 从根目录加载 config.env 文件

# 验证环境变量是否加载
print("=== 环境变量加载状态 ===")
print(f"🔑 OPENAI_API_KEY: {'✅ 已设置' if os.getenv('OPENAI_API_KEY') else '❌ 未设置'}")
print(f"🌐 OPENAI_BASE_URL: {os.getenv('OPENAI_BASE_URL', '未设置')}")
print(f"🤖 OPENAI_MODEL: {os.getenv('OPENAI_MODEL', '未设置')}")
print(f"🧠 EMBEDDING_BINDING: {os.getenv('EMBEDDING_BINDING', '未设置')}")
print(f"📊 EMBEDDING_MODEL: {os.getenv('EMBEDDING_MODEL', '未设置')}")
print(f"📏 EMBEDDING_DIM: {os.getenv('EMBEDDING_DIM', '未设置')}")
print(f"🗄️ QDRANT_URL: {os.getenv('QDRANT_URL', '未设置')}")
print("========================")

# 添加后端目录到Python路径
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    import uvicorn
    
    # 确保在正确的目录中运行
    os.chdir(backend_dir)
    
    # 启动服务器
    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    port = int(os.getenv("BACKEND_PORT", "8000"))
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )





