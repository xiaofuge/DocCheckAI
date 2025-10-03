from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from .config import config

from .database.connection import create_tables
from .models import regulation as regulation_model, manual as manual_model, upload_history as upload_history_model  # 确保模型被导入
from .routers import regulation, manual, compliance, vector
from .api import documents as documents_api

# 打印配置状态
config.print_config_status()

# 创建数据库表
create_tables()

app = FastAPI(
    title="QAAI - 智能产品说明书法规合规检查系统 (RAG版本)",
    description="基于RAG技术的产品说明书法规合规检查AI系统，支持向量数据库和智能检索",
    version="2.0.0"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(regulation.router)
app.include_router(manual.router)
app.include_router(compliance.router)
app.include_router(vector.router)
app.include_router(documents_api.router, prefix="/api")

# 创建上传目录
os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)

@app.get("/")
async def root():
    return {"message": "QAAI系统运行正常", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "message": "系统运行正常"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("DEBUG", "True").lower() == "true"
    )

