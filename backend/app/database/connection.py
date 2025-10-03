from sqlalchemy import create_engine, Column, String, DateTime, Integer, Text, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# 确保环境变量被加载
project_root = Path(__file__).parent.parent.parent.parent
config_path = project_root / "config.env"
load_dotenv(str(config_path))

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./qaai.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DocumentDB(Base):
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    document_type = Column(String, nullable=False)  # 简化为字符串类型
    status = Column(String, default="uploaded")  # 简化为字符串类型
    content = Column(Text)
    upload_time = Column(DateTime, default=datetime.utcnow)
    file_size = Column(Integer)

class ComplianceCheckDB(Base):
    __tablename__ = "compliance_checks"
    
    id = Column(String, primary_key=True, index=True)
    manual_id = Column(String, nullable=False)
    regulation_ids = Column(Text)  # JSON string
    status = Column(String, default="pending")
    result = Column(Text)  # JSON string
    check_time = Column(DateTime, default=datetime.utcnow)

def create_tables():
    # 导入所有模型以确保它们被注册到Base
    from ..models import upload_history, regulation, manual
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

