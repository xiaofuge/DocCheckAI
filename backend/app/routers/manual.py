"""
产品说明书管理API路由
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import uuid
import os
import shutil
from datetime import datetime
import logging

from ..models.database import get_db
from ..models.manual import Manual
from ..services.vector_service import get_vector_service
from ..services.document_processor import get_document_processor
from ..utils.ai_logger import ai_logger
from ..config import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/manuals", tags=["产品说明书管理"])

# 依赖注入
def get_vector_service_dep():
    return get_vector_service()

def get_document_processor_dep():
    return get_document_processor()

@router.get("/")
async def get_manuals(
    skip: int = 0,
    limit: int = 100,
    product_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取产品说明书列表"""
    try:
        query = db.query(Manual)
        if product_type:
            query = query.filter(Manual.product_type == product_type)
        
        manuals = query.offset(skip).limit(limit).all()
        
        # 转换为前端需要的格式
        manual_list = []
        for manual in manuals:
            manual_list.append({
                "id": manual.id,
                "title": manual.title,
                "filename": manual.filename or "未知文件",
                "file_size": manual.file_size or 0,
                "created_at": manual.created_at.isoformat() if manual.created_at else "",
                "status": manual.status or "completed"
            })
        
        return {
            "success": True,
            "data": manual_list,
            "total": len(manual_list)
        }
    except Exception as e:
        logger.error(f"获取产品说明书列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取列表失败: {str(e)}")

@router.get("/{manual_id}")
async def get_manual(manual_id: str, db: Session = Depends(get_db)):
    """获取特定产品说明书"""
    manual = db.query(Manual).filter(Manual.id == manual_id).first()
    if not manual:
        raise HTTPException(status_code=404, detail="产品说明书不存在")
    return manual

@router.post("/validate")
async def validate_manual_document(
    file: UploadFile = File(...),
    doc_processor = Depends(get_document_processor_dep)
):
    """验证产品说明书文档"""
    try:
        # 检查文件类型
        allowed_types = [
            'application/pdf',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/msword',
            'text/plain'
        ]
        
        if file.content_type not in allowed_types:
            return {
                "valid": False,
                "error": "不支持的文件格式，只支持PDF、Word和TXT文件",
                "error_type": "invalid_file_type",
                "file_info": {
                    "name": file.filename,
                    "type": file.content_type,
                    "size_mb": 0
                }
            }
        
        # 检查文件大小 (20MB)
        file_content = await file.read()
        file_size_mb = len(file_content) / (1024 * 1024)
        
        if file_size_mb > 20:
            return {
                "valid": False,
                "error": "文件大小超过20MB限制",
                "error_type": "file_too_large",
                "file_info": {
                    "name": file.filename,
                    "type": file.content_type,
                    "size_mb": round(file_size_mb, 2)
                }
            }
        
        # 尝试提取文档内容预览
        temp_file_path = f"/tmp/{uuid.uuid4()}_{file.filename}"
        with open(temp_file_path, "wb") as temp_file:
            temp_file.write(file_content)
        
        try:
            # 预处理文档
            preview_info = doc_processor.preview_document_processing(temp_file_path)
            
            return {
                "valid": True,
                "message": "文档验证通过，可以正常处理",
                "file_info": {
                    "name": file.filename,
                    "type": file.content_type,
                    "size_mb": round(file_size_mb, 2)
                },
                "processing_preview": preview_info
            }
            
        finally:
            # 清理临时文件
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                
    except Exception as e:
        logger.error(f"文档验证失败: {e}")
        return {
            "valid": False,
            "error": f"文档验证失败: {str(e)}",
            "error_type": "processing_error"
        }

@router.post("/upload")
async def upload_manual(
    title: str = Form(...),
    product_type: str = Form(...),
    manufacturer: str = Form(...),
    model: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service_dep),
    doc_processor = Depends(get_document_processor_dep)
):
    """上传产品说明书"""
    try:
        ai_logger.log_ai_info(f"开始上传产品说明书: {title}")
        
        # 生成唯一ID
        manual_id = str(uuid.uuid4())
        
        # 创建上传目录
        upload_dir = os.path.join(config.UPLOAD_FOLDER, "manuals")
        os.makedirs(upload_dir, exist_ok=True)
        
        # 保存文件
        file_extension = os.path.splitext(file.filename)[1]
        saved_filename = f"{manual_id}{file_extension}"
        file_path = os.path.join(upload_dir, saved_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = os.path.getsize(file_path)
        
        # 创建数据库记录
        manual = Manual(
            id=manual_id,
            title=title,
            product_type=product_type,
            manufacturer=manufacturer,
            model=model,
            description=description,
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            status='processing'
        )
        
        db.add(manual)
        db.commit()
        db.refresh(manual)
        
        try:
            # 处理文档并生成向量
            ai_logger.log_ai_info(f"开始处理产品说明书文档: {manual_id}")
            
            # 提取文本内容
            content = doc_processor.extract_text(file_path)
            
            # 分块处理
            chunks = doc_processor.split_text(content)
            
            # 生成向量并存储
            vector_service.store_manual_chunks(manual_id, chunks)
            
            # 更新状态为完成
            manual.status = 'completed'
            manual.content = content[:1000] + "..." if len(content) > 1000 else content  # 存储前1000字符作为预览
            db.commit()
            
            ai_logger.log_ai_info(f"产品说明书上传完成: {manual_id}, 分块数: {len(chunks)}")
            
            return {
                "success": True,
                "message": "产品说明书上传成功",
                "data": {
                    "id": manual_id,
                    "title": title,
                    "filename": file.filename,
                    "file_size": file_size,
                    "chunks_count": len(chunks),
                    "status": "completed"
                }
            }
            
        except Exception as processing_error:
            # 处理失败，更新状态
            manual.status = 'error'
            manual.error_message = str(processing_error)
            db.commit()
            
            ai_logger.log_ai_error(processing_error, f"产品说明书处理失败: {manual_id}")
            raise HTTPException(status_code=500, detail=f"文档处理失败: {str(processing_error)}")
            
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"上传产品说明书失败: {title}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")

@router.delete("/{manual_id}")
async def delete_manual(
    manual_id: str,
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service_dep)
):
    """删除产品说明书"""
    try:
        manual = db.query(Manual).filter(Manual.id == manual_id).first()
        if not manual:
            raise HTTPException(status_code=404, detail="产品说明书不存在")
        
        # 删除向量数据
        try:
            vector_service.delete_manual_vectors(manual_id)
        except Exception as e:
            logger.warning(f"删除向量数据失败: {e}")
        
        # 删除文件
        if manual.file_path and os.path.exists(manual.file_path):
            try:
                os.remove(manual.file_path)
            except Exception as e:
                logger.warning(f"删除文件失败: {e}")
        
        # 删除数据库记录
        db.delete(manual)
        db.commit()
        
        ai_logger.log_ai_info(f"产品说明书删除成功: {manual_id}")
        
        return {
            "success": True,
            "message": "产品说明书删除成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"删除产品说明书失败: {manual_id}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")

@router.put("/{manual_id}")
async def update_manual(
    manual_id: str,
    title: Optional[str] = None,
    product_type: Optional[str] = None,
    manufacturer: Optional[str] = None,
    model: Optional[str] = None,
    description: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """更新产品说明书信息"""
    try:
        manual = db.query(Manual).filter(Manual.id == manual_id).first()
        if not manual:
            raise HTTPException(status_code=404, detail="产品说明书不存在")
        
        # 更新字段
        if title is not None:
            manual.title = title
        if product_type is not None:
            manual.product_type = product_type
        if manufacturer is not None:
            manual.manufacturer = manufacturer
        if model is not None:
            manual.model = model
        if description is not None:
            manual.description = description
        
        manual.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(manual)
        
        return {
            "success": True,
            "message": "产品说明书信息更新成功",
            "data": manual
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新产品说明书失败: {e}")
        raise HTTPException(status_code=500, detail=f"更新失败: {str(e)}")

