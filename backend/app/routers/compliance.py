"""
合规检查API路由 - 真正调用LLM的版本
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import json
from datetime import datetime

from ..models.database import get_db
from ..models.manual import Manual
from ..models.regulation import Regulation
from ..models.document import ComplianceCheckRequest
from ..services.compliance_checker import ComplianceChecker
from ..utils.ai_logger import ai_logger

router = APIRouter(prefix="/api/compliance", tags=["合规检查"])

# 初始化合规检查服务
checker = ComplianceChecker()

@router.post("/check")
async def check_compliance(
    request: ComplianceCheckRequest,
    db: Session = Depends(get_db)
):
    """执行合规检查 - 真正调用LLM"""
    try:
        # 若未提供法规ID，则默认取全部法规
        if not getattr(request, 'regulation_ids', None) or len(request.regulation_ids) == 0:
            all_regs = db.query(Regulation.id).all()
            request.regulation_ids = [r.id for r in all_regs]
        ai_logger.log_ai_info(f"开始合规检查: 说明书ID={request.manual_id}, 法规数量={len(request.regulation_ids)}")
        
        # 从数据库获取说明书内容
        manual = db.query(Manual).filter(Manual.id == request.manual_id).first()
        if not manual:
            raise HTTPException(status_code=404, detail=f"未找到说明书: {request.manual_id}")
        
        if not manual.content:
            raise HTTPException(status_code=400, detail="说明书内容为空，请确保已正确处理文档")
        
        # 从数据库获取法规内容（默认已填充所有法规）
        regulations = db.query(Regulation).filter(Regulation.id.in_(request.regulation_ids)).all()
        if not regulations:
            raise HTTPException(status_code=404, detail="未找到指定的法规")
        
        regulation_contents = [reg.content for reg in regulations if reg.content]
        if not regulation_contents:
            raise HTTPException(status_code=400, detail="法规内容为空，请确保已正确处理法规文档")
        
        ai_logger.log_ai_info(f"准备进行LLM分析: 说明书长度={len(manual.content)}字符, 法规数量={len(regulation_contents)}个")
        
        # 若指定页码范围，则基于 "[页码 X]" 标记进行内容裁剪
        manual_content = manual.content
        if getattr(request, 'start_page', None) or getattr(request, 'end_page', None):
            try:
                start = request.start_page if request.start_page and request.start_page > 0 else 1
                end = request.end_page if request.end_page and (not request.start_page or request.end_page >= request.start_page) else None
                segments = manual_content.split("[页码 ")
                rebuilt = segments[0]
                for seg in segments[1:]:
                    try:
                        page_str, rest = seg.split("]", 1)
                        page_no = int(page_str.strip())
                    except Exception:
                        rebuilt += "[页码 " + seg
                        continue
                    if page_no >= start and (end is None or page_no <= end):
                        rebuilt += f"[页码 {page_no}]" + rest
                manual_content = rebuilt
            except Exception:
                manual_content = manual.content

        # 调用ComplianceChecker进行真正的LLM检查
        result = await checker.check_compliance(
            manual_content=manual_content,
            regulation_contents=regulation_contents,
            manual_id=request.manual_id,
            regulation_ids=request.regulation_ids
        )
        
        # 记录检查结果
        ai_logger.log_compliance_check(
            request.manual_id,
            request.regulation_ids,
            {
                "issues_count": len(result.issues),
                "status": result.status,
                "summary": result.summary[:100] + "..." if len(result.summary) > 100 else result.summary
            }
        )
        
        # 转换为API响应格式
        return {
            "check_id": result.check_id,
            "manual_id": result.manual_id,
            "regulation_ids": result.regulation_ids,
            "status": result.status,
            "result": {
                "issues": [
                    {
                        "level": issue.level,
                        "category": issue.category,
                        "description": issue.description,
                        "regulation_reference": issue.regulation_reference,
                        "suggestion": issue.suggestion
                    }
                    for issue in result.issues
                ],
                "summary": result.summary,
                "check_time": result.check_time.isoformat()
            }
        }
        
    except HTTPException:
        # 重新抛出HTTP异常
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"合规检查过程中发生错误: 说明书={request.manual_id}")
        raise HTTPException(
            status_code=500, 
            detail=f"合规检查失败: {str(e)}"
        )

@router.post("/check-simple")
async def check_compliance_simple(
    manual_id: str,
    regulation_ids: List[str],
    db: Session = Depends(get_db)
):
    """简化的合规检查接口 - 兼容原有调用方式"""
    request = ComplianceCheckRequest(
        manual_id=manual_id,
        regulation_ids=regulation_ids
    )
    return await check_compliance(request, db)

@router.get("/history")
async def get_compliance_history(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """获取合规检查历史"""
    # TODO: 实现历史记录存储和查询功能
    ai_logger.log_ai_info(f"查询合规检查历史: skip={skip}, limit={limit}")
    return {"history": [], "message": "历史记录功能待实现"}

@router.get("/status/{check_id}")
async def get_check_status(check_id: str, db: Session = Depends(get_db)):
    """获取检查状态"""
    # TODO: 实现检查状态查询
    ai_logger.log_ai_info(f"查询检查状态: {check_id}")
    return {"check_id": check_id, "status": "unknown", "message": "状态查询功能待实现"}

@router.post("/check-document")
async def check_document_compliance(
    file: UploadFile = File(...),
    document_type: str = Form(default="manual"),
    check_mode: str = Form(default="comprehensive"),
    db: Session = Depends(get_db)
):
    """直接上传文档进行合规检查"""
    try:
        ai_logger.log_ai_info(f"开始直接文档检查: 文件={file.filename}, 类型={document_type}, 模式={check_mode}")
        
        # 读取文件内容
        file_content = await file.read()
        
        # 检查文件是否为空
        if not file_content:
            raise HTTPException(status_code=400, detail="上传的文件为空")
        
        # 尝试解码文本内容
        try:
            # 尝试UTF-8解码
            manual_content = file_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                # 尝试GBK解码
                manual_content = file_content.decode('gbk')
            except UnicodeDecodeError:
                try:
                    # 尝试Shift-JIS解码（日文）
                    manual_content = file_content.decode('shift-jis')
                except UnicodeDecodeError:
                    raise HTTPException(status_code=400, detail="无法解码文件内容，请确保文件为文本格式")
        
        if not manual_content.strip():
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 获取所有法规作为参考（可选）
        regulations = []
        if check_mode == "comprehensive":
            all_regs = db.query(Regulation).all()
            regulations = [reg.content for reg in all_regs if reg.content]
        
        # 调用ComplianceChecker进行检查
        result = await checker.check_compliance(
            manual_content=manual_content,
            regulation_contents=regulations,
            manual_id=f"upload_{uuid.uuid4().hex[:8]}",  # 临时ID
            regulation_ids=[]  # 直接检查不需要具体的regulation_ids
        )
        
        ai_logger.log_ai_info(f"直接文档检查完成: 检查ID={result.check_id}, 问题数量={len(result.issues)}")
        
        # 将Pydantic模型转换为字典返回
        return {
            "check_id": result.check_id,
            "manual_id": result.manual_id,
            "regulation_ids": result.regulation_ids,
            "status": result.status,
            "issues": [
                {
                    "level": issue.level,
                    "category": issue.category,
                    "description": issue.description,
                    "regulation_reference": issue.regulation_reference,
                    "suggestion": issue.suggestion
                } for issue in result.issues
            ],
            "summary": result.summary,
            "check_time": result.check_time.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"直接文档检查失败: {file.filename}")
        raise HTTPException(
            status_code=500, 
            detail=f"文档检查失败: {str(e)}"
        )