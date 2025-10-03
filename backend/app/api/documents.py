from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
import json
import tempfile
from datetime import datetime

from ..database.connection import get_db, DocumentDB, ComplianceCheckDB
from ..models.document import Document, DocumentType, DocumentStatus, ComplianceCheckRequest, ComplianceCheckResult
from ..services.document_parser import DocumentParser
from ..services.compliance_checker import ComplianceChecker
from ..config import config

router = APIRouter()

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./data/uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form("manual"),
    db: Session = Depends(get_db)
):
    """上传文档"""
    try:
        # 生成唯一文件名
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        filename = f"{file_id}{file_extension}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        
        # 保存文件
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # 提取文本内容
        text_content = await DocumentParser.extract_text_from_file(file_path)
        
        # 转换文档类型
        doc_type = "regulation" if document_type == "regulation" else "manual"
        
        # 保存到数据库
        db_document = DocumentDB(
            id=file_id,
            filename=filename,
            original_filename=file.filename,
            document_type=doc_type,
            status="processed" if text_content else "error",
            content=text_content,
            upload_time=datetime.now(),
            file_size=len(content)
        )
        
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        return {
            "id": file_id,
            "filename": file.filename,
            "document_type": doc_type,
            "status": db_document.status,
            "message": "文档上传成功" if text_content else "文档上传成功，但内容提取失败"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档上传失败: {str(e)}")

@router.get("/documents")
async def list_documents(db: Session = Depends(get_db)):
    """获取文档列表"""
    documents = db.query(DocumentDB).all()
    return [
        {
            "id": doc.id,
            "filename": doc.original_filename,
            "document_type": doc.document_type,  # 直接使用字符串，不调用.value
            "status": doc.status,  # 直接使用字符串，不调用.value
            "upload_time": doc.upload_time,
            "file_size": doc.file_size
        }
        for doc in documents
    ]

@router.get("/documents/{document_id}")
async def get_document(document_id: str, db: Session = Depends(get_db)):
    """获取文档详情"""
    document = db.query(DocumentDB).filter(DocumentDB.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return {
        "id": document.id,
        "filename": document.original_filename,
        "document_type": document.document_type,
        "status": document.status,
        "content": document.content,
        "upload_time": document.upload_time,
        "file_size": document.file_size
    }

@router.post("/upload-temp")
async def upload_temp_document(
    file: UploadFile = File(...),
    document_type: str = Form("manual")
):
    """临时上传文档用于合规检查，不保存到数据库"""
    try:
        # 创建临时文件
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
        temp_path = temp_file.name
        
        # 保存文件内容
        with temp_file:
            content = await file.read()
            temp_file.write(content)
        
        # 提取文本内容
        text_content = await DocumentParser.extract_text_from_file(temp_path)
        
        if not text_content:
            # 清理临时文件
            os.unlink(temp_path)
            raise HTTPException(status_code=400, detail="无法提取文档内容")
        
        return {
            "temp_id": os.path.basename(temp_path),
            "temp_path": temp_path,
            "filename": file.filename,
            "document_type": document_type,
            "content": text_content,
            "message": "临时文档上传成功"
        }
        
    except Exception as e:
        # 清理临时文件
        if 'temp_path' in locals() and os.path.exists(temp_path):
            os.unlink(temp_path)
        raise HTTPException(status_code=500, detail=f"临时文档上传失败: {str(e)}")

@router.post("/check-compliance")
async def check_compliance(
    request: ComplianceCheckRequest,
    db: Session = Depends(get_db)
):
    """
    执行合规性检查
    
    ⚠️ 重要说明：合规检查过程中，产品说明书内容仅用于与法规进行对比分析，
    不会被保存到向量数据库或任何持久化存储中。只有法规文档会被保存到向量数据库。
    """
    try:
        # 需要导入Manual和Regulation模型
        from ..models.manual import Manual
        from ..models.regulation import Regulation
        
        # 若未提供法规ID，则默认选取所有法规文档
        if not getattr(request, 'regulation_ids', None) or len(request.regulation_ids) == 0:
            all_regs = db.query(Regulation.id).all()
            request.regulation_ids = [r.id for r in all_regs]

        # 获取产品说明书（从Manual表）
        manual = db.query(Manual).filter(Manual.id == request.manual_id).first()
        if not manual:
            raise HTTPException(status_code=404, detail="产品说明书不存在")
        
        if not manual.content:
            raise HTTPException(status_code=400, detail="产品说明书内容为空")
        
        # 获取法规文档（优先从Document表查找，如果没找到再从Regulation表查找）
        # 首先尝试从Document表中查找（按ID匹配）
        document_regulations = db.query(DocumentDB).filter(
            DocumentDB.id.in_(request.regulation_ids),
            DocumentDB.document_type == "regulation"
        ).all()
        
        # 如果Document表中找不到，再从Regulation表查找
        regulation_regulations = db.query(Regulation).filter(
            Regulation.id.in_(request.regulation_ids)
        ).all()
        
        # 合并结果，优先使用Document表的内容
        found_regulation_ids = set()
        regulation_contents = []
        
        # 添加Document表中的内容
        for doc_reg in document_regulations:
            if doc_reg.content:
                regulation_contents.append(doc_reg.content)
                found_regulation_ids.add(doc_reg.id)
        
        # 添加Regulation表中的内容（仅当Document表中没有对应ID时）
        for reg in regulation_regulations:
            if reg.id not in found_regulation_ids and reg.content:
                regulation_contents.append(reg.content)
                found_regulation_ids.add(reg.id)
        
        # 如果没有找到任何指定的法规文档，则使用所有可用的法规文档
        if len(found_regulation_ids) == 0:
            all_document_regulations = db.query(DocumentDB).filter(
                DocumentDB.document_type == "regulation"
            ).all()
            
            for doc_reg in all_document_regulations:
                if doc_reg.content:
                    regulation_contents.append(doc_reg.content)
                    found_regulation_ids.add(doc_reg.id)
        
        if len(regulation_contents) == 0:
            # 启用RAG时放宽校验：
            # - 如有 regulation_ids：后续将通过向量库检索片段
            # - 如无 regulation_ids：尝试自动填充为全部法规ID；若仍为空则才报错
            if config.USE_RAG:
                if not request.regulation_ids or len(request.regulation_ids) == 0:
                    all_regs = db.query(Regulation.id).all()
                    request.regulation_ids = [r.id for r in all_regs]
                # 经过自动填充后若仍无可用ID，才报错
                if not request.regulation_ids:
                    raise HTTPException(status_code=400, detail="没有可用的法规文档内容")
            else:
                raise HTTPException(status_code=400, detail="没有可用的法规文档内容")
        
        # 根据页码范围裁剪说明书内容（若指定）
        manual_content = manual.content
        if request.start_page or request.end_page:
            try:
                start = request.start_page if request.start_page and request.start_page > 0 else 1
                end = request.end_page if request.end_page and (not request.start_page or request.end_page >= request.start_page) else None
                # 内容中 `extract_text_from_pdf` 会插入形如 "[页码 X]" 的标记
                # 按该标记进行简单切片
                segments = manual_content.split("[页码 ")
                # segments[0] 可能是页码1前的前缀，保留
                rebuilt = segments[0]
                for seg in segments[1:]:
                    # seg 形如 "X]\n内容..."
                    try:
                        page_str, rest = seg.split("]", 1)
                        page_no = int(page_str.strip())
                    except Exception:
                        # 非标准片段，保留
                        rebuilt += "[页码 " + seg
                        continue
                    if page_no >= start and (end is None or page_no <= end):
                        rebuilt += f"[页码 {page_no}]" + rest
                manual_content = rebuilt
            except Exception:
                # 若裁剪失败，退回全文
                manual_content = manual.content

        # 执行合规性检查
        checker = ComplianceChecker()
        result = await checker.check_compliance(
            manual_content,
            regulation_contents,
            request.manual_id,
            request.regulation_ids
        )
        
        # 保存检查结果到数据库
        db_check = ComplianceCheckDB(
            id=result.check_id,
            manual_id=request.manual_id,
            regulation_ids=json.dumps(request.regulation_ids),
            status=result.status,
            result=json.dumps({
                "issues": [issue.dict() for issue in result.issues],
                "summary": result.summary
            }),
            check_time=result.check_time
        )
        
        db.add(db_check)
        db.commit()
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"合规性检查失败: {str(e)}")

@router.get("/compliance-checks")
async def list_compliance_checks(db: Session = Depends(get_db)):
    """获取合规性检查历史"""
    checks = db.query(ComplianceCheckDB).order_by(ComplianceCheckDB.check_time.desc()).all()
    
    result = []
    for check in checks:
        check_data = {
            "id": check.id,
            "manual_id": check.manual_id,
            "regulation_ids": json.loads(check.regulation_ids),
            "status": check.status,
            "check_time": check.check_time
        }
        
        if check.result:
            result_data = json.loads(check.result)
            check_data["summary"] = result_data.get("summary", "")
            check_data["issues_count"] = len(result_data.get("issues", []))
        
        result.append(check_data)
    
    return result

@router.get("/compliance-checks/{check_id}")
async def get_compliance_check(check_id: str, db: Session = Depends(get_db)):
    """获取合规性检查详情"""
    check = db.query(ComplianceCheckDB).filter(ComplianceCheckDB.id == check_id).first()
    if not check:
        raise HTTPException(status_code=404, detail="检查记录不存在")
    
    result_data = json.loads(check.result) if check.result else {}
    
    return {
        "id": check.id,
        "manual_id": check.manual_id,
        "regulation_ids": json.loads(check.regulation_ids),
        "status": check.status,
        "check_time": check.check_time,
        "issues": result_data.get("issues", []),
        "summary": result_data.get("summary", "")
    }
