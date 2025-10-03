"""
上传历史记录模型
"""

from sqlalchemy import Column, String, Text, DateTime, Integer, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
from ..database.connection import Base
import enum


class UploadStatus(enum.Enum):
    """上传状态枚举"""
    PENDING = "pending"          # 等待中
    PROCESSING = "processing"    # 处理中
    COMPLETED = "completed"      # 已完成
    FAILED = "failed"           # 失败
    CANCELLED = "cancelled"      # 已取消


class UploadType(enum.Enum):
    """上传类型枚举"""
    REGULATION = "regulation"    # 法规文档
    MANUAL = "manual"           # 说明书文档


class UploadHistory(Base):
    """上传历史记录"""
    __tablename__ = "upload_history"
    
    id = Column(String, primary_key=True)
    document_id = Column(String, nullable=False, comment="文档ID")
    document_type = Column(SQLEnum(UploadType), nullable=False, comment="文档类型")
    filename = Column(String, nullable=False, comment="文件名")
    file_size = Column(Integer, comment="文件大小(字节)")
    
    # 状态信息
    status = Column(SQLEnum(UploadStatus), default=UploadStatus.PENDING, comment="上传状态")
    progress = Column(Integer, default=0, comment="处理进度(0-100)")
    
    # 处理信息
    total_chunks = Column(Integer, default=0, comment="总分块数")
    processed_chunks = Column(Integer, default=0, comment="已处理分块数")
    
    # 结果信息
    error_message = Column(Text, comment="错误信息")
    success_message = Column(Text, comment="成功信息")
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
    started_at = Column(DateTime(timezone=True), comment="开始处理时间")
    completed_at = Column(DateTime(timezone=True), comment="完成时间")
    
    def to_dict(self):
        """转换为字典"""
        return {
            "id": self.id,
            "document_id": self.document_id,
            "document_type": self.document_type.value if self.document_type else None,
            "filename": self.filename,
            "file_size": self.file_size,
            "status": self.status.value if self.status else None,
            "progress": self.progress,
            "total_chunks": self.total_chunks,
            "processed_chunks": self.processed_chunks,
            "error_message": self.error_message,
            "success_message": self.success_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }

