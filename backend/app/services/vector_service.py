"""
向量数据库服务
支持 Qdrant 作为向量存储后端
"""

import os
import json
import uuid
import hashlib
import logging
from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime
from qdrant_client import QdrantClient
from qdrant_client.http import models
from qdrant_client.http.models import Distance, VectorParams
import tiktoken

from .embedding_service import get_embedding_service
from ..models.database import get_db
from ..models.regulation import Regulation
from ..models.manual import Manual
from ..utils.ai_logger import ai_logger
from ..config import Config

logger = logging.getLogger(__name__)

class VectorDocument:
    """向量文档数据类"""
    
    def __init__(self, 
                 doc_id: str,
                 content: str,
                 metadata: Dict[str, Any],
                 embedding: Optional[List[float]] = None):
        self.doc_id = doc_id
        self.content = content
        self.metadata = metadata
        self.embedding = embedding


class VectorService:
    """向量数据库服务 - 基于Qdrant"""
    
    def __init__(self, 
                 qdrant_url: str = "http://localhost:6333",
                 regulation_collection_name: str = "qaai_documents",
                 manual_collection_name: str = "qaai_documents_Manu",
                 vector_dimension: int = 1536):
        """
        初始化向量服务
        
        Args:
            qdrant_url: Qdrant服务器地址
            regulation_collection_name: 法规集合名称
            manual_collection_name: 说明书集合名称
            vector_dimension: 向量维度
        """
        self.qdrant_url = qdrant_url
        self.regulation_collection_name = regulation_collection_name
        self.manual_collection_name = manual_collection_name
        self.vector_dimension = vector_dimension
        self.embedding_service = get_embedding_service()
        
        try:
            # 初始化Qdrant客户端
            self.client = QdrantClient(url=qdrant_url)
            
            # 创建集合（如果不存在）
            self._ensure_collection_exists(self.regulation_collection_name)
            self._ensure_collection_exists(self.manual_collection_name)
            
            logger.info(f"Qdrant向量服务初始化成功，地址: {qdrant_url}, 法规集合: {regulation_collection_name}, 说明书集合: {manual_collection_name}")
            
        except Exception as e:
            logger.error(f"Qdrant初始化失败: {str(e)}")
            raise
    
    def _ensure_collection_exists(self, collection_name: str):
        """确保集合存在"""
        try:
            # 检查集合是否存在
            collections = self.client.get_collections()
            collection_exists = any(
                collection.name == collection_name 
                for collection in collections.collections
            )
            
            if not collection_exists:
                # 创建集合
                self.client.create_collection(
                    collection_name=collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_dimension,
                        distance=Distance.COSINE
                    )
                )
                logger.info(f"创建Qdrant集合: {collection_name}")
            else:
                logger.info(f"Qdrant集合已存在: {collection_name}")
                
        except Exception as e:
            logger.error(f"创建Qdrant集合失败: {str(e)}")
            raise
    
    def _get_collection_name_by_type(self, document_type: str) -> str:
        """根据文档类型获取对应的集合名称"""
        if document_type == "regulation":
            return self.regulation_collection_name
        elif document_type == "manual":
            return self.manual_collection_name
        else:
            raise ValueError(f"未知的文档类型: {document_type}")

    def _calculate_chunk_stats(self, text: str) -> Dict[str, Any]:
        """计算分块的统计信息"""
        try:
            # 计算token数量
            encoding = tiktoken.get_encoding("cl100k_base")
            token_count = len(encoding.encode(text))
            
            # 计算词数
            word_count = len(text.split())
            
            # 计算内容哈希
            content_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
            
            return {
                "token_count": token_count,
                "word_count": word_count,
                "content_hash": content_hash,
                "character_count": len(text)
            }
        except Exception as e:
            logger.warning(f"计算分块统计信息失败: {str(e)}")
            return {
                "token_count": len(text) // 4,  # 近似值
                "word_count": len(text.split()),
                "content_hash": hashlib.md5(text.encode('utf-8')).hexdigest(),
                "character_count": len(text)
            }
    
    def _count_existing_documents(self, document_type: str, document_id: str) -> int:
        """统计已存在的文档数量"""
        try:
            # 根据文档类型获取集合名称
            collection_name = self._get_collection_name_by_type(document_type)

            # 构建过滤条件
            filter_conditions = [
                models.FieldCondition(
                    key="document_id",
                    range=models.Range(gte=0)  # 匹配所有非负document_id
                )
            ]
            
            # 如果提供了document_hash，则添加过滤条件
            if document_hash:
                filter_conditions.append(
                    models.FieldCondition(
                        key="document_hash",
                        match=models.MatchValue(value=document_hash)
                    )
                )

            # 执行搜索请求，只返回数量
            search_result = self.client.count(
                collection_name=collection_name,
                query_filter=models.Filter(
                    must=filter_conditions
                ),
                exact=True
            )
            return search_result.count
        except Exception as e:
            logger.error(f"统计Qdrant集合 {collection_name} 文档数量失败: {str(e)}")
            return 0
    
    def add_regulation_document(self, 
                               regulation_id: str,
                               content_chunks: List[str],
                               metadata: Dict[str, Any] = None,
                               batch_size: int = 50) -> Dict[str, Any]:
        """
        添加法规文档到向量数据库
        
        Args:
            regulation_id: 法规ID
            content_chunks: 文档内容分块列表
            metadata: 元数据
            batch_size: 批处理大小
            
        Returns:
            包含处理结果的字典
        """
        try:
            if not content_chunks:
                raise ValueError("内容分块不能为空")
            
            # 检查是否已存在相同文档，如果存在则先删除
            existing_count = self._count_existing_documents("regulation", regulation_id)
            if existing_count > 0:
                logger.info(f"发现已存在的法规文档 {regulation_id}，删除旧数据")
                self.delete_document("regulation", regulation_id)
            
            # 获取法规信息
            db = next(get_db())
            regulation = db.query(Regulation).filter(
                Regulation.id == regulation_id
            ).first()
            
            if not regulation:
                raise ValueError(f"法规不存在: {regulation_id}")
            
            # 准备基础元数据
            base_metadata = {
                "regulation_id": regulation_id,
                "regulation_title": regulation.title,
                "regulation_category": regulation.category,
                "regulation_source": regulation.source or "",
                "regulation_effective_date": regulation.effective_date.isoformat() if regulation.effective_date else "",
                "document_type": "regulation",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat()
            }
            
            if metadata:
                base_metadata.update(metadata)
            
            # 分批处理嵌入向量生成
            logger.info(f"开始为法规 {regulation_id} 生成 {len(content_chunks)} 个分块的嵌入向量")
            all_embeddings = []
            processed_chunks = 0
            
            for i in range(0, len(content_chunks), batch_size):
                batch_chunks = content_chunks[i:i + batch_size]
                batch_embeddings = self.embedding_service.get_embeddings(batch_chunks)
                all_embeddings.extend(batch_embeddings)
                processed_chunks += len(batch_chunks)
                
                logger.info(f"已处理 {processed_chunks}/{len(content_chunks)} 个分块的向量生成")
            
            # 准备文档数据
            doc_ids = []
            points = []
            failed_chunks = []
            
            for i, (chunk, embedding) in enumerate(zip(content_chunks, all_embeddings)):
                try:
                    doc_id = f"{regulation_id}_chunk_{i}"
                    doc_ids.append(doc_id)
                    
                    # 计算分块的文本统计信息
                    chunk_stats = self._calculate_chunk_stats(chunk)
                    
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "doc_id": doc_id,
                        "chunk_index": i,
                        "chunk_size": len(chunk),
                        "token_count": chunk_stats["token_count"],
                        "word_count": chunk_stats["word_count"],
                        "content": chunk,  # 在Qdrant中存储内容
                        "content_hash": chunk_stats["content_hash"]
                    })
                    
                    # 创建Qdrant点
                    point = models.PointStruct(
                        id=str(uuid.uuid4()),  # 使用UUID作为点ID
                        vector=embedding,
                        payload=chunk_metadata
                    )
                    points.append(point)
                    
                except Exception as e:
                    logger.warning(f"处理分块 {i} 失败: {str(e)}")
                    failed_chunks.append({"index": i, "error": str(e)})
                    continue
            
            if not points:
                raise ValueError("没有成功处理的分块")
            
            # 批量插入到Qdrant
            batch_count = 0
            for i in range(0, len(points), batch_size):
                batch_points = points[i:i + batch_size]
                self.client.upsert(
                    collection_name=self.regulation_collection_name,
                    points=batch_points
                )
                batch_count += 1
                logger.info(f"已插入批次 {batch_count}/{(len(points) + batch_size - 1) // batch_size}")
            
            # 准备返回结果
            result = {
                "success": True,
                "regulation_id": regulation_id,
                "regulation_title": regulation.title,
                "document_ids": doc_ids,
                "total_chunks": len(content_chunks),
                "successful_chunks": len(doc_ids),
                "failed_chunks": len(failed_chunks),
                "failed_details": failed_chunks,
                "processing_time": datetime.now().isoformat()
            }
            
            logger.info(f"成功添加法规文档 {regulation_id}，共 {len(doc_ids)} 个分块")
            ai_logger.log_ai_info(f"向量数据库添加法规: {regulation.title}, 成功分块数: {len(doc_ids)}, 失败分块数: {len(failed_chunks)}")
            
            return result
            
        except Exception as e:
            ai_logger.log_ai_error(e, f"添加法规文档到向量数据库失败: {regulation_id}")
            raise
    
    def add_manual_document(self,
                           manual_id: str,
                           content_chunks: List[str],
                           metadata: Dict[str, Any] = None) -> List[str]:
        """
        添加产品说明书到向量数据库
        
        Args:
            manual_id: 说明书ID
            content_chunks: 文档内容分块列表
            metadata: 元数据
            
        Returns:
            添加的文档ID列表
        """
        try:
            if not content_chunks:
                raise ValueError("内容分块不能为空")
            
            # 获取说明书信息
            db = next(get_db())
            manual = db.query(Manual).filter(Manual.id == manual_id).first()
            
            if not manual:
                raise ValueError(f"产品说明书不存在: {manual_id}")
            
            # 准备基础元数据
            base_metadata = {
                "manual_id": manual_id,
                "manual_title": manual.title,
                "manual_product_type": getattr(manual, 'product_type', ''),
                "manual_manufacturer": getattr(manual, 'manufacturer', ''),
                "document_type": "manual",
                "created_at": datetime.now().isoformat()
            }
            
            if metadata:
                base_metadata.update(metadata)
            
            # 生成嵌入向量
            logger.info(f"为说明书 {manual_id} 生成 {len(content_chunks)} 个分块的嵌入向量")
            embeddings = self.embedding_service.get_embeddings(content_chunks)
            
            # 准备文档数据
            doc_ids = []
            points = []
            
            for i, (chunk, embedding) in enumerate(zip(content_chunks, embeddings)):
                doc_id = f"{manual_id}_chunk_{i}"
                doc_ids.append(doc_id)
                
                chunk_metadata = base_metadata.copy()
                chunk_metadata.update({
                    "chunk_index": i,
                    "chunk_size": len(chunk),
                    "content": chunk  # 在Qdrant中存储内容
                })
                
                # 创建Qdrant点
                point = models.PointStruct(
                    id=str(uuid.uuid4()),  # 使用UUID作为点ID
                    vector=embedding,
                    payload=chunk_metadata
                )
                points.append(point)
            
            # 批量插入到Qdrant
            self.client.upsert(
                collection_name=self.manual_collection_name,
                points=points
            )
            
            logger.info(f"成功添加说明书文档 {manual_id}，共 {len(doc_ids)} 个分块")
            ai_logger.log_ai_info(f"向量数据库添加说明书: {manual.title}, 分块数: {len(doc_ids)}")
            
            return doc_ids
            
        except Exception as e:
            ai_logger.log_ai_error(e, f"添加说明书文档到向量数据库失败: {manual_id}")
            raise
    
    def search_relevant_regulations(self,
                                   query: str,
                                   top_k: int = 5,
                                   regulation_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        搜索相关的法规内容
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            regulation_ids: 限定搜索的法规ID列表
            
        Returns:
            相关法规内容列表
        """
        try:
            # 生成查询向量
            query_embedding = self.embedding_service.get_embedding(query)
            
            # 准备查询过滤条件
            filter_conditions = [
                models.FieldCondition(
                    key="document_type",
                    match=models.MatchValue(value="regulation")
                )
            ]
            
            if regulation_ids:
                filter_conditions.append(
                    models.FieldCondition(
                        key="regulation_id",
                        match=models.MatchAny(any=regulation_ids)
                    )
                )
            
            query_filter = models.Filter(
                must=filter_conditions
            ) if len(filter_conditions) > 1 else models.Filter(
                must=[filter_conditions[0]]
            )
            
            # 在Qdrant中搜索
            search_results = self.client.search(
                collection_name=self.regulation_collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True
            )
            
            # 格式化结果
            relevant_docs = []
            for result in search_results:
                doc = {
                    "id": result.payload.get("regulation_id", "") + "_chunk_" + str(result.payload.get("chunk_index", 0)),
                    "content": result.payload.get("content", ""),
                    "metadata": {k: v for k, v in result.payload.items() if k != "content"},
                    "similarity": result.score,
                }
                relevant_docs.append(doc)
            
            # 记录详细的向量搜索日志
            query_preview = query[:100] + "..." if len(query) > 100 else query
            ai_logger.log_vector_search(
                query_preview=query_preview,
                top_k=top_k,
                results=relevant_docs,
                collection=self.regulation_collection_name
            )
            
            logger.info(f"法规搜索完成，查询: '{query[:50]}...'，返回 {len(relevant_docs)} 个结果")
            ai_logger.log_ai_info(f"🔍 向量搜索法规完成 | 查询长度: {len(query)} | Top-{top_k} | 实际结果: {len(relevant_docs)}")
            
            return relevant_docs
            
        except Exception as e:
            ai_logger.log_ai_error(e, f"搜索相关法规失败: {query}")
            raise

    def search_relevant_regulations_with_scores(self,
                                                query: str,
                                                top_k: int = 10,
                                                regulation_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        与现有检查器兼容的检索方法：返回包含 content 与 similarity 的结果项。
        等价于 search_relevant_regulations，但方法名对齐 ComplianceChecker 的调用。
        """
        # 直接复用已有实现，确保字段结构一致
        return self.search_relevant_regulations(
            query=query,
            top_k=top_k,
            regulation_ids=regulation_ids
        )
    
    def search_similar_manuals(self,
                              query: str,
                              top_k: int = 5,
                              manual_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """
        搜索相似的产品说明书内容
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            manual_ids: 限定搜索的说明书ID列表
            
        Returns:
            相似说明书内容列表
        """
        try:
            # 生成查询向量
            query_embedding = self.embedding_service.get_embedding(query)
            
            # 准备查询过滤条件
            filter_conditions = [
                models.FieldCondition(
                    key="document_type",
                    match=models.MatchValue(value="manual")
                )
            ]
            
            if manual_ids:
                filter_conditions.append(
                    models.FieldCondition(
                        key="manual_id",
                        match=models.MatchAny(any=manual_ids)
                    )
                )
            
            query_filter = models.Filter(
                must=filter_conditions
            ) if len(filter_conditions) > 1 else models.Filter(
                must=[filter_conditions[0]]
            )
            
            # 在Qdrant中搜索
            search_results = self.client.search(
                collection_name=self.manual_collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=top_k,
                with_payload=True
            )
            
            # 格式化结果
            similar_docs = []
            for result in search_results:
                doc = {
                    "id": result.payload.get("manual_id", "") + "_chunk_" + str(result.payload.get("chunk_index", 0)),
                    "content": result.payload.get("content", ""),
                    "metadata": {k: v for k, v in result.payload.items() if k != "content"},
                    "similarity": result.score,
                }
                similar_docs.append(doc)
            
            logger.info(f"说明书搜索完成，查询: '{query[:50]}...'，返回 {len(similar_docs)} 个结果")
            ai_logger.log_ai_info(f"向量搜索说明书: {query[:100]}, 结果数: {len(similar_docs)}")
            
            return similar_docs
            
        except Exception as e:
            ai_logger.log_ai_error(e, f"搜索相似说明书失败: {query}")
            raise
    
    def delete_document(self, document_type: str, document_id: str) -> bool:
        """
        删除文档及其所有分块
        
        Args:
            document_type: 文档类型 ("regulation" 或 "manual")
            document_id: 文档ID
            
        Returns:
            是否删除成功
        """
        try:
            # 构建过滤条件
            filter_condition = models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_type",
                        match=models.MatchValue(value=document_type)
                    ),
                    models.FieldCondition(
                        key=f"{document_type}_id",
                        match=models.MatchValue(value=document_id)
                    )
                ]
            )
            
            # 删除匹配的点
            delete_result = self.client.delete(
                collection_name=self._get_collection_name_by_type(document_type),
                points_selector=models.FilterSelector(
                    filter=filter_condition
                )
            )
            
            logger.info(f"删除 {document_type} 文档 {document_id}")
            return True
                
        except Exception as e:
            ai_logger.log_ai_error(e, f"删除文档失败: {document_type}/{document_id}")
            raise
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取向量数据库统计信息"""
        try:
            # 获取集合信息
            collection_info = self.client.get_collection(self.regulation_collection_name)
            
            # 统计不同类型的文档数量
            regulations_count = self.client.count(
                collection_name=self.regulation_collection_name,
                count_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_type",
                            match=models.MatchValue(value="regulation")
                        )
                    ]
                )
            ).count
            
            manuals_count = self.client.count(
                collection_name=self.manual_collection_name,
                count_filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_type",
                            match=models.MatchValue(value="manual")
                        )
                    ]
                )
            ).count
            
            return {
                "storage_type": "qdrant",
                "qdrant_url": self.qdrant_url,
                "collection_name": self.regulation_collection_name,
                "regulations_count": regulations_count,
                "manuals_count": manuals_count,
                "total_documents": collection_info.points_count,
                "vector_dimension": self.vector_dimension,
                "embedding_provider": self.embedding_service.provider
            }
            
        except Exception as e:
            logger.error(f"获取统计信息失败: {str(e)}")
            return {}
    
    def store_manual_chunks(self, manual_id: str, content_chunks: List[str]) -> List[str]:
        """
        存储产品说明书分块到向量数据库
        
        Args:
            manual_id: 产品说明书ID
            content_chunks: 内容分块列表
            
        Returns:
            文档ID列表
        """
        return self.add_manual_document(manual_id, content_chunks)
    
    def delete_manual_vectors(self, manual_id: str) -> bool:
        """
        删除产品说明书的所有向量数据
        
        Args:
            manual_id: 产品说明书ID
            
        Returns:
            删除是否成功
        """
        try:
            # 搜索该产品说明书的所有向量点
            search_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="manual_id",
                        match=models.MatchValue(value=manual_id)
                    )
                ]
            )
            
            # 获取所有相关点的ID
            search_result = self.client.scroll(
                collection_name=self.manual_collection_name,
                scroll_filter=search_filter,
                limit=1000,  # 假设一个说明书不会超过1000个分块
                with_payload=False,
                with_vectors=False
            )
            
            if search_result[0]:  # 如果找到了点
                point_ids = [point.id for point in search_result[0]]
                
                # 删除这些点
                self.client.delete(
                    collection_name=self.manual_collection_name,
                    points_selector=models.PointIdsList(
                        points=point_ids
                    )
                )
                
                logger.info(f"成功删除产品说明书 {manual_id} 的 {len(point_ids)} 个向量点")
                ai_logger.log_ai_info(f"向量数据库删除产品说明书: {manual_id}, 删除点数: {len(point_ids)}")
            else:
                logger.info(f"产品说明书 {manual_id} 在向量数据库中未找到数据")
            
            return True
            
        except Exception as e:
            logger.error(f"删除产品说明书向量数据失败: {manual_id}, 错误: {str(e)}")
            ai_logger.log_ai_error(e, f"删除产品说明书向量数据失败: {manual_id}")
            return False


# 全局向量服务实例
vector_service = None

def get_vector_service() -> VectorService:
    """获取全局向量服务实例"""
    global vector_service
    
    if vector_service is None:
        # from ..config import config # 这一行不再需要
        
        qdrant_url = Config.QDRANT_URL
        regulation_collection_name = Config.QDRANT_COLLECTION_NAME
        manual_collection_name = Config.QDRANT_COLLECTION_NAME_MANUALS
        vector_dimension = Config.VECTOR_DIMENSION
        
        vector_service = VectorService(
            qdrant_url=qdrant_url,
            regulation_collection_name=regulation_collection_name,
            manual_collection_name=manual_collection_name,
            vector_dimension=vector_dimension
        )
        
        logger.info(f"初始化Qdrant向量服务: {Config.QDRANT_URL}, 法规集合: {Config.QDRANT_COLLECTION_NAME}, 说明书集合: {Config.QDRANT_COLLECTION_NAME_MANUALS}, 维度: {Config.VECTOR_DIMENSION}")
    
    return vector_service