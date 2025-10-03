"""
统一的配置管理模块
"""
import os
from typing import Optional
from dotenv import load_dotenv

# 加载环境变量，优先从项目根目录加载
import sys
from pathlib import Path

# 获取项目根目录路径
project_root = Path(__file__).parent.parent.parent
config_path = project_root / "config.env"

load_dotenv(str(config_path))  # 加载根目录的config.env文件

class Config:
    """应用配置类"""
    
    # OpenAI 配置
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
    OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0.1"))
    OPENAI_MAX_TOKENS: int = int(os.getenv("OPENAI_MAX_TOKENS", "2000"))
    OPENAI_TOP_P: float = float(os.getenv("OPENAI_TOP_P", "1.0"))
    OPENAI_FREQUENCY_PENALTY: float = float(os.getenv("OPENAI_FREQUENCY_PENALTY", "0.0"))
    OPENAI_PRESENCE_PENALTY: float = float(os.getenv("OPENAI_PRESENCE_PENALTY", "0.0"))
    OPENAI_TIMEOUT: int = int(os.getenv("OPENAI_TIMEOUT", "30"))
    
    # 嵌入模型配置
    EMBEDDING_BINDING: str = os.getenv("EMBEDDING_BINDING", "openai")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    EMBEDDING_DIM: int = int(os.getenv("EMBEDDING_DIM", "1536"))
    EMBEDDING_BINDING_HOST: str = os.getenv("EMBEDDING_BINDING_HOST", "https://api.openai.com/v1")
    EMBEDDING_BINDING_API_KEY: str = os.getenv("EMBEDDING_BINDING_API_KEY", "")
    
    # 向量数据库配置
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_COLLECTION_NAME: str = os.getenv("QDRANT_COLLECTION_NAME", "qaai_documents")
    QDRANT_COLLECTION_NAME_MANUALS: str = os.getenv("QDRANT_COLLECTION_NAME_MANUALS", "qaai_documents_Manu")
    VECTOR_DIMENSION: int = int(os.getenv("VECTOR_DIMENSION", os.getenv("EMBEDDING_DIM", "1536")))
    
    # 数据库配置
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./qaai.db")
    
    # 服务器配置
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
    
    # 前端配置
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    
    # 文件上传配置
    UPLOAD_FOLDER: str = os.getenv("UPLOAD_FOLDER", "./data/uploads")
    
    # RAG 配置
    USE_RAG: bool = os.getenv("USE_RAG", "true").lower() == "true"
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "10"))
    RAG_SIMILARITY_THRESHOLD: float = float(os.getenv("RAG_SIMILARITY_THRESHOLD", "0.7"))
    
    # 文档处理配置
    DOC_CHUNK_SIZE: int = int(os.getenv("DOC_CHUNK_SIZE", "1000"))
    DOC_CHUNK_OVERLAP: int = int(os.getenv("DOC_CHUNK_OVERLAP", "200"))
    DOC_MIN_CHUNK_SIZE: int = int(os.getenv("DOC_MIN_CHUNK_SIZE", "100"))
    
    # 合规检查配置
    MAX_COMPLIANCE_CHUNKS: int = int(os.getenv("MAX_COMPLIANCE_CHUNKS", "10"))  # 最大检查段落数
    SAVE_COMPLIANCE_DOCUMENTS: bool = os.getenv("SAVE_COMPLIANCE_DOCUMENTS", "false").lower() == "true"  # 是否在合规检查时保存检查对象文档

    @classmethod
    def validate_config(cls) -> bool:
        """验证必要的配置是否存在"""
        required_configs = [
            ("OPENAI_API_KEY", cls.OPENAI_API_KEY),
            ("EMBEDDING_BINDING_API_KEY", cls.EMBEDDING_BINDING_API_KEY),
        ]
        
        missing_configs = []
        for name, value in required_configs:
            if not value:
                missing_configs.append(name)
        
        if missing_configs:
            print(f"❌ 缺少必要的配置: {', '.join(missing_configs)}")
            return False
        
        return True
    
    @classmethod
    def print_config_status(cls):
        """打印配置状态"""
        print("=== 环境变量配置状态 ===")
        print(f"🔑 OPENAI_API_KEY: {'✅ 已设置' if cls.OPENAI_API_KEY else '❌ 未设置'}")
        print(f"🌐 OPENAI_BASE_URL: {cls.OPENAI_BASE_URL}")
        print(f"🤖 OPENAI_MODEL: {cls.OPENAI_MODEL}")
        print(f"🧠 EMBEDDING_BINDING: {cls.EMBEDDING_BINDING}")
        print(f"📊 EMBEDDING_MODEL: {cls.EMBEDDING_MODEL}")
        print(f"📏 EMBEDDING_DIM: {cls.EMBEDDING_DIM}")
        print(f"🗄️ QDRANT_URL: {cls.QDRANT_URL}")
        print(f"📁 DATABASE_URL: {cls.DATABASE_URL}")
        print(f"🌍 FRONTEND_URL: {cls.FRONTEND_URL}")
        print("========================")

# 创建全局配置实例
config = Config()

