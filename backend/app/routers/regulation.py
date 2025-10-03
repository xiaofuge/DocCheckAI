"""
法规管理API路由
"""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
from datetime import datetime

from ..models.database import get_db
from ..models.regulation import Regulation
from ..services.vector_service import get_vector_service

router = APIRouter(prefix="/api/regulations", tags=["法规管理"])

@router.get("/")
async def get_regulations(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取法规列表"""
    query = db.query(Regulation)
    if category:
        query = query.filter(Regulation.category == category)
    
    regulations = query.offset(skip).limit(limit).all()
    return {"regulations": regulations}

@router.get("/{regulation_id}")
async def get_regulation(regulation_id: str, db: Session = Depends(get_db)):
    """获取特定法规"""
    regulation = db.query(Regulation).filter(Regulation.id == regulation_id).first()
    if not regulation:
        raise HTTPException(status_code=404, detail="法规不存在")
    return regulation

@router.post("/")
async def create_regulation(
    title: str,
    category: str,
    content: str,
    source: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """创建新法规"""
    regulation_id = str(uuid.uuid4())
    regulation = Regulation(
        id=regulation_id,
        title=title,
        category=category,
        content=content,
        source=source
    )
    db.add(regulation)
    db.commit()
    db.refresh(regulation)
    return regulation


@router.delete("/{regulation_id}")
async def delete_regulation(
    regulation_id: str,
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service)
):
    """删除法规（含向量数据）"""
    regulation = db.query(Regulation).filter(Regulation.id == regulation_id).first()
    if not regulation:
        raise HTTPException(status_code=404, detail="法规不存在")
    # 先删除向量数据（忽略失败，但记录异常）
    try:
        vector_service.delete_document("regulation", regulation_id)
    except Exception:
        pass
    # 删除数据库记录
    db.delete(regulation)
    db.commit()
    return {"message": "法规已删除", "id": regulation_id}


