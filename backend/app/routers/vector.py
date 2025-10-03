"""
向量数据库API路由
提供文档上传、检索和管理功能
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Form
from fastapi.responses import JSONResponse
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from ..models.database import get_db
from ..models.regulation import Regulation
from ..models.manual import Manual
from ..models.upload_history import UploadHistory
from ..services.vector_service import get_vector_service
from ..services.document_processor import get_document_processor
from ..utils.ai_logger import ai_logger
from qdrant_client.http import models

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/vector", tags=["向量数据库"])

# 依赖注入
def get_vector_service_dep():
    return get_vector_service()

def get_document_processor_dep():
    return get_document_processor()


@router.post("/upload-regulation")
async def upload_regulation_document(
    regulation_id: str = Form(...),
    file: UploadFile = File(...),
    replace_existing: bool = Form(default=True),
    # 可选的新法规信息字段
    title: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    source: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service_dep),
    doc_processor = Depends(get_document_processor_dep)
):
    """
    上传法规文档到向量数据库
    
    Args:
        regulation_id: 法规ID
        file: PDF文件
        replace_existing: 是否替换已存在的文档
    """
    start_time = datetime.now()
    processing_log = []
    
    # 创建上传历史记录
    import uuid
    from ..models.upload_history import UploadHistory, UploadStatus, UploadType
    upload_id = str(uuid.uuid4())
    
    upload_record = UploadHistory(
        id=upload_id,
        document_id=regulation_id,
        document_type=UploadType.REGULATION,
        filename=file.filename,
        file_size=0,  # 将在读取文件后更新
        status=UploadStatus.PENDING,
        progress=0
    )
    db.add(upload_record)
    db.commit()
    
    try:
        # 1. 验证输入参数
        processing_log.append({"step": "validation", "status": "started", "time": datetime.now().isoformat()})
        
        if not regulation_id or not regulation_id.strip():
            raise HTTPException(status_code=400, detail="法规ID不能为空")
        
        # 检查是否是临时法规ID
        is_temp_regulation = regulation_id.startswith('temp_')
        regulation = None
        
        if is_temp_regulation:
            # 临时法规：验证必需字段并创建新法规
            if not title or not title.strip():
                raise HTTPException(status_code=400, detail="新法规标题不能为空")
            if not category or not category.strip():
                raise HTTPException(status_code=400, detail="新法规分类不能为空")
            
            # 生成新的法规ID
            import uuid
            new_regulation_id = str(uuid.uuid4())
            
            # 创建新法规记录
            regulation = Regulation(
                id=new_regulation_id,
                title=title.strip(),
                category=category.strip(),
                source=source.strip() if source else None,
                content=""  # 将从PDF中提取
            )
            
            db.add(regulation)
            db.commit()
            db.refresh(regulation)
            
            # 更新regulation_id为实际的ID
            regulation_id = new_regulation_id
            
            processing_log.append({
                "step": "regulation_creation",
                "status": "completed",
                "time": datetime.now().isoformat(),
                "details": {
                    "new_regulation_id": regulation_id,
                    "title": regulation.title,
                    "category": regulation.category
                }
            })
        else:
            # 验证已存在的法规
            regulation = db.query(Regulation).filter(Regulation.id == regulation_id).first()
            if not regulation:
                raise HTTPException(status_code=404, detail=f"法规不存在: {regulation_id}")
        
        # 2. 验证文件
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名不能为空")
            
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="只支持PDF文件格式")
        
        # 读取文件内容
        file_content = await file.read()
        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 更新上传记录的文件大小
        upload_record.file_size = len(file_content)
        upload_record.status = UploadStatus.PROCESSING
        upload_record.progress = 5
        upload_record.started_at = datetime.now()
        db.commit()
            
        # 检查文件大小 (限制为50MB)
        max_file_size = 50 * 1024 * 1024  # 50MB
        if len(file_content) > max_file_size:
            raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({max_file_size / (1024*1024):.1f}MB)")
        
        processing_log.append({
            "step": "validation", 
            "status": "completed", 
            "time": datetime.now().isoformat(),
            "details": {
                "file_name": file.filename,
                "file_size": len(file_content),
                "regulation_title": regulation.title
            }
        })
        
        # 3. 处理PDF文档
        processing_log.append({"step": "pdf_processing", "status": "started", "time": datetime.now().isoformat()})
        
        logger.info(f"开始处理法规文档: {regulation.title} ({file.filename})")
        
        try:
            chunks = doc_processor.process_pdf_file(
                pdf_content=file_content,
                metadata={
                    "regulation_id": regulation_id,
                    "regulation_title": regulation.title,
                    "regulation_category": regulation.category,
                    "regulation_source": regulation.source or "",
                    "file_name": file.filename,
                    "upload_time": datetime.now().isoformat()
                }
            )
        except Exception as pdf_error:
            processing_log.append({
                "step": "pdf_processing", 
                "status": "failed", 
                "time": datetime.now().isoformat(),
                "error": str(pdf_error)
            })
            raise HTTPException(status_code=400, detail=f"PDF处理失败: {str(pdf_error)}")
        
        if not chunks:
            processing_log.append({
                "step": "pdf_processing", 
                "status": "failed", 
                "time": datetime.now().isoformat(),
                "error": "未生成有效分块"
            })
            raise HTTPException(status_code=400, detail="文档处理失败，未生成有效分块")
        
        processing_log.append({
            "step": "pdf_processing", 
            "status": "completed", 
            "time": datetime.now().isoformat(),
            "details": {
                "total_chunks": len(chunks),
                "total_characters": sum(len(chunk.content) for chunk in chunks)
            }
        })
        
        # 🔧 修复：将提取的完整文档内容保存到数据库
        full_content = "\n\n".join(chunk.content for chunk in chunks)
        regulation.content = full_content
        db.commit()
        
        processing_log.append({
            "step": "content_save", 
            "status": "completed", 
            "time": datetime.now().isoformat(),
            "details": {
                "content_length": len(full_content)
            }
        })
        
        # 更新上传记录的分块信息
        upload_record.total_chunks = len(chunks)
        upload_record.progress = 20
        db.commit()
        
        # 4. 向量化处理
        processing_log.append({"step": "vectorization", "status": "started", "time": datetime.now().isoformat()})
        
        chunk_contents = [chunk.content for chunk in chunks]
        
        try:
            vector_result = vector_service.add_regulation_document(
                regulation_id=regulation_id,
                content_chunks=chunk_contents,
                metadata={
                    "file_name": file.filename,
                    "file_size": len(file_content),
                    "chunk_count": len(chunks),
                    "replace_existing": replace_existing,
                    "upload_time": datetime.now().isoformat()
                }
            )
        except Exception as vector_error:
            processing_log.append({
                "step": "vectorization", 
                "status": "failed", 
                "time": datetime.now().isoformat(),
                "error": str(vector_error)
            })
            raise HTTPException(status_code=500, detail=f"向量化处理失败: {str(vector_error)}")
        
        processing_log.append({
            "step": "vectorization", 
            "status": "completed", 
            "time": datetime.now().isoformat(),
            "details": vector_result
        })
        
        # 更新上传记录为完成状态
        upload_record.processed_chunks = vector_result['successful_chunks']
        upload_record.progress = 100
        upload_record.status = UploadStatus.COMPLETED
        upload_record.completed_at = datetime.now()
        upload_record.success_message = f"成功处理 {vector_result['successful_chunks']} 个分块"
        db.commit()
        
        # 5. 获取统计信息
        doc_stats = doc_processor.get_chunk_statistics(chunks)
        
        # 计算处理时间
        total_time = (datetime.now() - start_time).total_seconds()
        
        ai_logger.log_ai_info(
            f"法规文档上传成功: {regulation.title}, "
            f"成功分块数: {vector_result['successful_chunks']}, "
            f"失败分块数: {vector_result['failed_chunks']}, "
            f"处理时间: {total_time:.2f}秒"
        )
        
        return {
            "success": True,
            "message": "法规文档上传成功",
            "regulation_id": regulation_id,
            "regulation_title": regulation.title,
            "file_info": {
                "name": file.filename,
                "size": len(file_content),
                "size_mb": round(len(file_content) / (1024 * 1024), 2)
            },
            "processing_result": vector_result,
            "document_statistics": doc_stats,
            "processing_time_seconds": round(total_time, 2),
            "processing_log": processing_log
        }
        
    except HTTPException as he:
        # 更新上传记录为失败状态
        upload_record.status = UploadStatus.FAILED
        upload_record.error_message = he.detail
        upload_record.completed_at = datetime.now()
        db.commit()
        raise
    except Exception as e:
        total_time = (datetime.now() - start_time).total_seconds()
        processing_log.append({
            "step": "error", 
            "status": "failed", 
            "time": datetime.now().isoformat(),
            "error": str(e)
        })
        
        # 更新上传记录为失败状态
        upload_record.status = UploadStatus.FAILED
        upload_record.error_message = str(e)
        upload_record.completed_at = datetime.now()
        db.commit()
        
        ai_logger.log_ai_error(e, f"上传法规文档失败: {regulation_id}, 处理时间: {total_time:.2f}秒")
        
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": f"上传失败: {str(e)}",
                "regulation_id": regulation_id,
                "processing_time_seconds": round(total_time, 2),
                "processing_log": processing_log
            }
        )


@router.post("/upload-manual")
async def upload_manual_document(
    manual_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service_dep),
    doc_processor = Depends(get_document_processor_dep)
):
    """
    上传产品说明书到向量数据库
    """
    try:
        # 验证说明书是否存在
        manual = db.query(Manual).filter(Manual.id == manual_id).first()
        if not manual:
            raise HTTPException(status_code=404, detail=f"产品说明书不存在: {manual_id}")
        
        # 检查文件类型
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="只支持PDF文件")
        
        # 读取文件内容
        file_content = await file.read()
        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 处理文档
        logger.info(f"开始处理说明书文档: {manual.title}")
        chunks = doc_processor.process_pdf_file(
            pdf_content=file_content,
            metadata={
                "manual_id": manual_id,
                "manual_title": manual.title,
                "manual_category": manual.category,
                "file_name": file.filename
            }
        )
        
        if not chunks:
            raise HTTPException(status_code=400, detail="文档处理失败，未生成有效分块")
        
        # 🔧 修复：将提取的完整文档内容保存到数据库
        full_content = "\n\n".join(chunk.content for chunk in chunks)
        manual.content = full_content
        db.commit()
        
        # 添加到向量数据库
        chunk_contents = [chunk.content for chunk in chunks]
        doc_ids = vector_service.add_manual_document(
            manual_id=manual_id,
            content_chunks=chunk_contents,
            metadata={
                "file_name": file.filename,
                "file_size": len(file_content),
                "chunk_count": len(chunks)
            }
        )
        
        # 获取统计信息
        stats = doc_processor.get_chunk_statistics(chunks)
        
        ai_logger.log_ai_info(f"说明书文档上传成功: {manual.title}, 分块数: {len(doc_ids)}")
        
        return {
            "success": True,
            "message": f"说明书文档上传成功",
            "manual_id": manual_id,
            "manual_title": manual.title,
            "document_ids": doc_ids,
            "statistics": stats
        }
        
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"上传说明书文档失败: {manual_id}")
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@router.post("/search-regulations")
async def search_regulations(
    query: str,
    top_k: int = 10,
    regulation_ids: Optional[List[str]] = None,
    min_similarity: float = 0.0,
    vector_service = Depends(get_vector_service_dep)
):
    """
    搜索相关法规内容
    """
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="查询内容不能为空")
        
        # 执行向量搜索
        results = vector_service.search_relevant_regulations(
            query=query,
            top_k=top_k,
            regulation_ids=regulation_ids
        )
        
        # 过滤相似度
        filtered_results = [
            result for result in results 
            if result['similarity'] >= min_similarity
        ]
        
        ai_logger.log_ai_info(f"法规搜索: '{query[:50]}...', 结果数: {len(filtered_results)}")
        
        return {
            "success": True,
            "query": query,
            "total_results": len(filtered_results),
            "results": filtered_results
        }
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"搜索法规失败: {query}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post("/search-manuals")
async def search_manuals(
    query: str,
    top_k: int = 10,
    manual_ids: Optional[List[str]] = None,
    min_similarity: float = 0.0,
    vector_service = Depends(get_vector_service_dep)
):
    """
    搜索相似产品说明书内容
    """
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="查询内容不能为空")
        
        # 执行向量搜索
        results = vector_service.search_similar_manuals(
            query=query,
            top_k=top_k,
            manual_ids=manual_ids
        )
        
        # 过滤相似度
        filtered_results = [
            result for result in results 
            if result['similarity'] >= min_similarity
        ]
        
        ai_logger.log_ai_info(f"说明书搜索: '{query[:50]}...', 结果数: {len(filtered_results)}")
        
        return {
            "success": True,
            "query": query,
            "total_results": len(filtered_results),
            "results": filtered_results
        }
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"搜索说明书失败: {query}")
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.delete("/document/{document_type}/{document_id}")
async def delete_document(
    document_type: str,
    document_id: str,
    vector_service = Depends(get_vector_service_dep)
):
    """
    删除文档及其向量数据
    """
    try:
        if document_type not in ["regulation", "manual"]:
            raise HTTPException(status_code=400, detail="文档类型必须是 'regulation' 或 'manual'")
        
        # 删除向量数据
        success = vector_service.delete_document(document_type, document_id)
        
        if success:
            ai_logger.log_ai_info(f"删除文档成功: {document_type}/{document_id}")
            return {
                "success": True,
                "message": f"文档删除成功",
                "document_type": document_type,
                "document_id": document_id
            }
        else:
            raise HTTPException(status_code=404, detail="文档不存在")
            
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"删除文档失败: {document_type}/{document_id}")
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


@router.get("/stats")
async def get_vector_stats(
    vector_service = Depends(get_vector_service_dep)
):
    """
    获取向量数据库统计信息
    """
    try:
        stats = vector_service.get_collection_stats()
        
        return {
            "success": True,
            "statistics": stats
        }
        
    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取统计信息失败: {str(e)}")


@router.post("/test-embedding")
async def test_embedding(
    text: str,
    vector_service = Depends(get_vector_service_dep)
):
    """
    测试文本嵌入功能
    """
    try:
        if not text.strip():
            raise HTTPException(status_code=400, detail="测试文本不能为空")
        
        # 获取嵌入向量
        embedding = vector_service.embedding_service.get_embedding(text)
        
        return {
            "success": True,
            "text": text,
            "embedding_dimension": len(embedding),
            "embedding_provider": vector_service.embedding_service.provider,
            "embedding_model": vector_service.embedding_service.model_name,
            "embedding_preview": embedding[:10]  # 只显示前10个维度
        }
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"测试嵌入失败: {text}")
        raise HTTPException(status_code=500, detail=f"测试失败: {str(e)}")


@router.post("/batch-upload-regulations")
async def batch_upload_regulations(
    files: List[UploadFile] = File(...),
    regulation_ids: List[str] = Form(...),
    replace_existing: bool = Form(default=True),
    max_concurrent: int = Form(default=3),
    db: Session = Depends(get_db),
    vector_service = Depends(get_vector_service_dep),
    doc_processor = Depends(get_document_processor_dep)
):
    """
    批量上传法规文档
    
    Args:
        files: PDF文件列表
        regulation_ids: 法规ID列表
        replace_existing: 是否替换已存在的文档
        max_concurrent: 最大并发处理数
    """
    start_time = datetime.now()
    
    try:
        # 验证输入
        if len(files) != len(regulation_ids):
            raise HTTPException(status_code=400, detail="文件数量与法规ID数量不匹配")
        
        if len(files) == 0:
            raise HTTPException(status_code=400, detail="没有文件要处理")
            
        if len(files) > 20:  # 限制批量上传数量
            raise HTTPException(status_code=400, detail="批量上传文件数量不能超过20个")
        
        if max_concurrent < 1 or max_concurrent > 5:
            max_concurrent = 3
        
        # 验证所有法规是否存在
        regulations = {}
        missing_regulations = []
        
        for regulation_id in regulation_ids:
            regulation = db.query(Regulation).filter(Regulation.id == regulation_id).first()
            if regulation:
                regulations[regulation_id] = regulation
            else:
                missing_regulations.append(regulation_id)
        
        if missing_regulations:
            raise HTTPException(
                status_code=400, 
                detail=f"以下法规不存在: {', '.join(missing_regulations)}"
            )
        
        # 初始化结果跟踪
        results = []
        total_chunks = 0
        total_successful_chunks = 0
        total_failed_chunks = 0
        
        # 处理每个文件
        for i, (file, regulation_id) in enumerate(zip(files, regulation_ids)):
            file_start_time = datetime.now()
            regulation = regulations[regulation_id]
            
            try:
                logger.info(f"处理文件 {i+1}/{len(files)}: {file.filename} -> {regulation.title}")
                
                # 验证文件
                if not file.filename.lower().endswith('.pdf'):
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": "只支持PDF文件格式",
                        "processing_time_seconds": 0
                    })
                    continue
                
                # 读取文件内容
                file_content = await file.read()
                if len(file_content) == 0:
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": "文件内容为空",
                        "processing_time_seconds": 0
                    })
                    continue
                
                # 检查文件大小
                max_file_size = 50 * 1024 * 1024  # 50MB
                if len(file_content) > max_file_size:
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": f"文件大小超过限制 ({max_file_size / (1024*1024):.1f}MB)",
                        "processing_time_seconds": 0
                    })
                    continue
                
                # 处理PDF文档
                try:
                    chunks = doc_processor.process_pdf_file(
                        pdf_content=file_content,
                        metadata={
                            "regulation_id": regulation_id,
                            "regulation_title": regulation.title,
                            "regulation_category": regulation.category,
                            "regulation_source": regulation.source or "",
                            "file_name": file.filename,
                            "batch_upload": True,
                            "upload_time": datetime.now().isoformat()
                        }
                    )
                except Exception as pdf_error:
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": f"PDF处理失败: {str(pdf_error)}",
                        "processing_time_seconds": (datetime.now() - file_start_time).total_seconds()
                    })
                    continue
                
                if not chunks:
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": "未生成有效分块",
                        "processing_time_seconds": (datetime.now() - file_start_time).total_seconds()
                    })
                    continue
                
                # 向量化处理
                chunk_contents = [chunk.content for chunk in chunks]
                
                try:
                    vector_result = vector_service.add_regulation_document(
                        regulation_id=regulation_id,
                        content_chunks=chunk_contents,
                        metadata={
                            "file_name": file.filename,
                            "file_size": len(file_content),
                            "chunk_count": len(chunks),
                            "replace_existing": replace_existing,
                            "batch_upload": True,
                            "upload_time": datetime.now().isoformat()
                        }
                    )
                    
                    file_processing_time = (datetime.now() - file_start_time).total_seconds()
                    
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": True,
                        "file_size_mb": round(len(file_content) / (1024 * 1024), 2),
                        "total_chunks": vector_result["total_chunks"],
                        "successful_chunks": vector_result["successful_chunks"],
                        "failed_chunks": vector_result["failed_chunks"],
                        "document_ids": vector_result["document_ids"][:10],  # 只返回前10个ID
                        "processing_time_seconds": round(file_processing_time, 2)
                    })
                    
                    total_chunks += vector_result["total_chunks"]
                    total_successful_chunks += vector_result["successful_chunks"]
                    total_failed_chunks += vector_result["failed_chunks"]
                    
                except Exception as vector_error:
                    results.append({
                        "regulation_id": regulation_id,
                        "regulation_title": regulation.title,
                        "file_name": file.filename,
                        "success": False,
                        "error": f"向量化处理失败: {str(vector_error)}",
                        "processing_time_seconds": (datetime.now() - file_start_time).total_seconds()
                    })
                    continue
                
            except Exception as e:
                results.append({
                    "regulation_id": regulation_id,
                    "regulation_title": regulation.title,
                    "file_name": file.filename,
                    "success": False,
                    "error": f"处理失败: {str(e)}",
                    "processing_time_seconds": (datetime.now() - file_start_time).total_seconds()
                })
        
        # 统计结果
        success_count = sum(1 for r in results if r["success"])
        total_count = len(results)
        total_processing_time = (datetime.now() - start_time).total_seconds()
        
        ai_logger.log_ai_info(
            f"批量上传法规完成: {success_count}/{total_count} 成功, "
            f"总分块数: {total_chunks}, 成功分块数: {total_successful_chunks}, "
            f"失败分块数: {total_failed_chunks}, 处理时间: {total_processing_time:.2f}秒"
        )
        
        return {
            "success": True,
            "message": f"批量上传完成，成功: {success_count}/{total_count}",
            "summary": {
                "total_files": total_count,
                "successful_files": success_count,
                "failed_files": total_count - success_count,
                "total_chunks": total_chunks,
                "successful_chunks": total_successful_chunks,
                "failed_chunks": total_failed_chunks,
                "total_processing_time_seconds": round(total_processing_time, 2),
                "average_time_per_file": round(total_processing_time / total_count, 2) if total_count > 0 else 0
            },
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        total_processing_time = (datetime.now() - start_time).total_seconds()
        ai_logger.log_ai_error(e, f"批量上传法规失败, 处理时间: {total_processing_time:.2f}秒")
        
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "message": f"批量上传失败: {str(e)}",
                "total_processing_time_seconds": round(total_processing_time, 2)
            }
        )


@router.post("/validate-regulation-document")
async def validate_regulation_document(
    regulation_id: str = Form(...),
    file: UploadFile = File(...),
    # 可选的新法规信息字段
    title: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    source: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    doc_processor = Depends(get_document_processor_dep)
):
    """
    验证法规文档是否可以正常处理（不实际上传）
    
    Args:
        regulation_id: 法规ID（如果是temp_开头则表示新法规）
        file: PDF文件
        title: 新法规标题（当regulation_id是临时ID时必需）
        category: 新法规分类（当regulation_id是临时ID时必需）
        source: 新法规来源（可选）
    """
    try:
        # 检查是否是临时法规ID
        is_temp_regulation = regulation_id.startswith('temp_')
        regulation = None
        
        if is_temp_regulation:
            # 临时法规验证：检查必需字段
            if not title or not title.strip():
                raise HTTPException(status_code=400, detail="新法规标题不能为空")
            if not category or not category.strip():
                raise HTTPException(status_code=400, detail="新法规分类不能为空")
            
            # 创建临时法规信息用于验证
            regulation_info = {
                "id": regulation_id,
                "title": title.strip(),
                "category": category.strip(),
                "source": source.strip() if source else ""
            }
        else:
            # 验证已存在的法规
            regulation = db.query(Regulation).filter(Regulation.id == regulation_id).first()
            if not regulation:
                raise HTTPException(status_code=404, detail=f"法规不存在: {regulation_id}")
            
            regulation_info = {
                "id": regulation.id,
                "title": regulation.title,
                "category": regulation.category,
                "source": regulation.source or ""
            }
        
        # 验证文件
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="只支持PDF文件格式")
        
        file_content = await file.read()
        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 检查文件大小
        max_file_size = 50 * 1024 * 1024  # 50MB
        if len(file_content) > max_file_size:
            raise HTTPException(status_code=400, detail=f"文件大小超过限制 ({max_file_size / (1024*1024):.1f}MB)")
        
        # 尝试处理PDF（不保存）
        try:
            chunks = doc_processor.process_pdf_file(
                pdf_content=file_content,
                metadata={
                    "regulation_id": regulation_id,
                    "regulation_title": regulation_info["title"],
                    "regulation_category": regulation_info["category"],
                    "regulation_source": regulation_info["source"],
                    "file_name": file.filename,
                    "validation_only": True
                }
            )
        except Exception as pdf_error:
            return {
                "valid": False,
                "error": f"PDF处理失败: {str(pdf_error)}",
                "error_type": "pdf_processing",
                "file_info": {
                    "name": file.filename,
                    "size": len(file_content),
                    "size_mb": round(len(file_content) / (1024 * 1024), 2)
                }
            }
        
        if not chunks:
            return {
                "valid": False,
                "error": "未能从PDF中提取到有效内容",
                "error_type": "no_content",
                "file_info": {
                    "name": file.filename,
                    "size": len(file_content),
                    "size_mb": round(len(file_content) / (1024 * 1024), 2)
                }
            }
        
        # 获取统计信息
        stats = doc_processor.get_chunk_statistics(chunks)
        
        return {
            "valid": True,
            "message": "文档验证通过，可以正常处理",
            "is_temp_regulation": is_temp_regulation,
            "regulation_info": regulation_info,
            "file_info": {
                "name": file.filename,
                "size": len(file_content),
                "size_mb": round(len(file_content) / (1024 * 1024), 2)
            },
            "processing_preview": {
                "total_chunks": len(chunks),
                "estimated_tokens": stats["total_tokens"],
                "estimated_processing_time": len(chunks) * 0.5,  # 估算处理时间
                "chunk_statistics": stats
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        ai_logger.log_ai_error(e, f"验证法规文档失败: {regulation_id}")
        return {
            "valid": False,
            "error": f"验证失败: {str(e)}",
            "error_type": "validation_error"
        }


@router.get("/document-status/{document_type}/{document_id}")
async def get_document_status(
    document_type: str,
    document_id: str,
    vector_service = Depends(get_vector_service_dep)
):
    """
    获取文档在向量数据库中的状态
    
    Args:
        document_type: 文档类型 ("regulation" 或 "manual")
        document_id: 文档ID
    """
    try:
        if document_type not in ["regulation", "manual"]:
            raise HTTPException(status_code=400, detail="文档类型必须是 'regulation' 或 'manual'")
        
        # 统计文档分块数量
        chunk_count = vector_service._count_existing_documents(document_type, document_id)
        
        if chunk_count == 0:
            return {
                "exists": False,
                "document_type": document_type,
                "document_id": document_id,
                "chunk_count": 0,
                "message": "文档不存在于向量数据库中"
            }
        
        # 获取文档详细信息（查询前几个分块的元数据）
        try:
            filter_conditions = [
                models.FieldCondition(
                    key="document_type",
                    match=models.MatchValue(value=document_type)
                ),
                models.FieldCondition(
                    key=f"{document_type}_id",
                    match=models.MatchValue(value=document_id)
                )
            ]
            
            query_filter = models.Filter(must=filter_conditions)
            
            # 搜索获取元数据
            search_results = vector_service.client.scroll(
                collection_name=vector_service.collection_name,
                scroll_filter=query_filter,
                limit=5,  # 只获取前5个分块的信息
                with_payload=True,
                with_vectors=False
            )
            
            if search_results[0]:
                first_chunk = search_results[0][0]
                metadata = first_chunk.payload
                
                return {
                    "exists": True,
                    "document_type": document_type,
                    "document_id": document_id,
                    "chunk_count": chunk_count,
                    "document_info": {
                        "title": metadata.get(f"{document_type}_title", ""),
                        "category": metadata.get(f"{document_type}_category", ""),
                        "created_at": metadata.get("created_at", ""),
                        "updated_at": metadata.get("updated_at", ""),
                        "file_name": metadata.get("file_name", ""),
                        "file_size": metadata.get("file_size", 0)
                    },
                    "message": f"文档存在，包含 {chunk_count} 个分块"
                }
            else:
                return {
                    "exists": True,
                    "document_type": document_type,
                    "document_id": document_id,
                    "chunk_count": chunk_count,
                    "message": f"文档存在，包含 {chunk_count} 个分块，但无法获取详细信息"
                }
                
        except Exception as detail_error:
            logger.warning(f"获取文档详细信息失败: {str(detail_error)}")
            return {
                "exists": True,
                "document_type": document_type,
                "document_id": document_id,
                "chunk_count": chunk_count,
                "message": f"文档存在，包含 {chunk_count} 个分块"
            }
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"获取文档状态失败: {document_type}/{document_id}")
        raise HTTPException(status_code=500, detail=f"获取状态失败: {str(e)}")


@router.get("/processing-health")
async def get_processing_health(
    vector_service = Depends(get_vector_service_dep)
):
    """
    获取向量处理系统的健康状态
    """
    try:
        health_status = {
            "status": "healthy",
            "timestamp": datetime.now().isoformat(),
            "services": {}
        }
        
        # 检查向量数据库连接
        try:
            collections = vector_service.client.get_collections()
            health_status["services"]["qdrant"] = {
                "status": "healthy",
                "collections_count": len(collections.collections),
                "target_collection_exists": any(
                    c.name == vector_service.collection_name 
                    for c in collections.collections
                )
            }
        except Exception as qdrant_error:
            health_status["services"]["qdrant"] = {
                "status": "unhealthy",
                "error": str(qdrant_error)
            }
            health_status["status"] = "degraded"
        
        # 检查嵌入服务
        try:
            test_embedding = vector_service.embedding_service.get_embedding("测试文本")
            health_status["services"]["embedding"] = {
                "status": "healthy",
                "provider": vector_service.embedding_service.provider,
                "model": vector_service.embedding_service.model_name,
                "dimension": len(test_embedding)
            }
        except Exception as embedding_error:
            health_status["services"]["embedding"] = {
                "status": "unhealthy",
                "error": str(embedding_error)
            }
            health_status["status"] = "degraded"
        
        # 获取统计信息
        try:
            stats = vector_service.get_collection_stats()
            health_status["statistics"] = stats
        except Exception as stats_error:
            health_status["statistics"] = {"error": str(stats_error)}
        
        return health_status
        
    except Exception as e:
        ai_logger.log_ai_error(e, "获取处理健康状态失败")
        return {
            "status": "unhealthy",
            "timestamp": datetime.now().isoformat(),
            "error": str(e)
        }


@router.get("/upload-history")
async def get_upload_history(
    limit: int = 50,
    offset: int = 0,
    status: Optional[str] = None,
    document_type: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取上传历史记录
    
    Args:
        limit: 返回记录数限制
        offset: 偏移量
        status: 过滤状态
        document_type: 过滤文档类型
    """
    try:
        query = db.query(UploadHistory)
        
        # 状态过滤
        if status:
            from ..models.upload_history import UploadStatus
            try:
                status_enum = UploadStatus(status)
                query = query.filter(UploadHistory.status == status_enum)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的状态值: {status}")
        
        # 文档类型过滤
        if document_type:
            from ..models.upload_history import UploadType
            try:
                type_enum = UploadType(document_type)
                query = query.filter(UploadHistory.document_type == type_enum)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"无效的文档类型: {document_type}")
        
        # 按创建时间倒序排列
        query = query.order_by(UploadHistory.created_at.desc())
        
        # 获取总数
        total = query.count()
        
        # 分页
        records = query.offset(offset).limit(limit).all()
        
        return {
            "total": total,
            "records": [record.to_dict() for record in records],
            "limit": limit,
            "offset": offset
        }
        
    except Exception as e:
        ai_logger.log_ai_error(e, "获取上传历史失败")
        raise HTTPException(status_code=500, detail=f"获取上传历史失败: {str(e)}")


@router.get("/upload-history/{upload_id}")
async def get_upload_detail(
    upload_id: str,
    db: Session = Depends(get_db)
):
    """获取特定上传记录的详细信息"""
    try:
        record = db.query(UploadHistory).filter(UploadHistory.id == upload_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="上传记录不存在")
        
        return record.to_dict()
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"获取上传详情失败: {upload_id}")
        raise HTTPException(status_code=500, detail=f"获取上传详情失败: {str(e)}")


@router.delete("/upload-history/{upload_id}")
async def delete_upload_record(
    upload_id: str,
    db: Session = Depends(get_db)
):
    """删除上传历史记录"""
    try:
        record = db.query(UploadHistory).filter(UploadHistory.id == upload_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="上传记录不存在")
        
        db.delete(record)
        db.commit()
        
        return {"message": "上传记录已删除", "id": upload_id}
        
    except Exception as e:
        ai_logger.log_ai_error(e, f"删除上传记录失败: {upload_id}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"删除上传记录失败: {str(e)}")


@router.get("/upload-statistics")
async def get_upload_statistics(db: Session = Depends(get_db)):
    """获取上传统计信息"""
    try:
        from sqlalchemy import func
        from ..models.upload_history import UploadStatus, UploadType
        
        # 按状态统计
        status_stats = db.query(
            UploadHistory.status,
            func.count(UploadHistory.id).label('count')
        ).group_by(UploadHistory.status).all()
        
        # 按类型统计
        type_stats = db.query(
            UploadHistory.document_type,
            func.count(UploadHistory.id).label('count')
        ).group_by(UploadHistory.document_type).all()
        
        # 最近24小时统计
        from datetime import datetime, timedelta
        yesterday = datetime.now() - timedelta(days=1)
        recent_count = db.query(UploadHistory).filter(
            UploadHistory.created_at >= yesterday
        ).count()
        
        return {
            "status_statistics": [
                {"status": stat.status.value if stat.status else "unknown", "count": stat.count}
                for stat in status_stats
            ],
            "type_statistics": [
                {"type": stat.document_type.value if stat.document_type else "unknown", "count": stat.count}
                for stat in type_stats
            ],
            "recent_uploads": recent_count,
            "total_uploads": db.query(UploadHistory).count()
        }
        
    except Exception as e:
        ai_logger.log_ai_error(e, "获取上传统计失败")
        raise HTTPException(status_code=500, detail=f"获取上传统计失败: {str(e)}")
