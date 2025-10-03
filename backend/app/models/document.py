from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum

class DocumentType(str, Enum):
    REGULATION = "regulation"
    MANUAL = "manual"

class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    ERROR = "error"

class DocumentUpload(BaseModel):
    filename: str
    document_type: DocumentType

class Document(BaseModel):
    id: Optional[str] = None
    filename: str
    original_filename: str
    document_type: DocumentType
    status: DocumentStatus = DocumentStatus.UPLOADED
    content: Optional[str] = None
    upload_time: datetime
    file_size: int

class ComplianceCheckRequest(BaseModel):
    regulation_ids: List[str]
    manual_id: str
    # 可选页码范围（基于PDF页，1为起始）。若未提供则检查全文
    start_page: Optional[int] = None
    end_page: Optional[int] = None

class TempFileInfo(BaseModel):
    temp_path: str
    content: str
    document_type: str

class ComplianceCheckTempRequest(BaseModel):
    regulation_ids: Optional[List[str]] = []  # 数据库中的法规文档ID
    manual_id: Optional[str] = None  # 数据库中的说明书ID
    temp_manual: Optional[TempFileInfo] = None  # 临时上传的说明书
    temp_regulations: Optional[List[TempFileInfo]] = []  # 临时上传的法规文档

class ComplianceIssue(BaseModel):
    level: str  # "high", "medium", "low"
    category: str
    description: str
    regulation_reference: str
    suggestion: Optional[str] = None

class ComplianceCheckResult(BaseModel):
    check_id: str
    manual_id: str
    regulation_ids: List[str]
    status: str
    issues: List[ComplianceIssue]
    summary: str
    check_time: datetime

