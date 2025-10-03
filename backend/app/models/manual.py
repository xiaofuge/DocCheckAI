"""
产品说明书模型
"""

from sqlalchemy import Column, String, DateTime, Text, Integer
from datetime import datetime
from ..database.connection import Base

class Manual(Base):
    __tablename__ = "manuals"
    
    id = Column(String, primary_key=True, index=True)
    title = Column(String, nullable=False)
    product_type = Column(String, nullable=False)  # 产品类型
    manufacturer = Column(String, nullable=False)  # 制造商
    model = Column(String)  # 产品型号
    description = Column(Text)  # 产品描述
    filename = Column(String)  # 原始文件名
    file_path = Column(String)  # 文件存储路径
    file_size = Column(Integer)  # 文件大小
    content = Column(Text)  # 提取的文本内容
    status = Column(String, default='processing')  # 处理状态: processing, completed, error
    error_message = Column(Text)  # 错误信息
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
