"""
嵌入向量服务
"""

import os
import time
from typing import List, Optional
from openai import OpenAI
import tiktoken
from ..utils.ai_logger import ai_logger


class EmbeddingService:
    """嵌入向量服务"""
    
    def __init__(self):
        from ..config import Config
        
        # 使用统一配置
        api_key = Config.EMBEDDING_BINDING_API_KEY or Config.OPENAI_API_KEY
        base_url = Config.EMBEDDING_BINDING_HOST or Config.OPENAI_BASE_URL
        
        if not api_key:
            raise ValueError("EMBEDDING_BINDING_API_KEY 或 OPENAI_API_KEY 环境变量未设置")
        
        # 增加超时配置和重试机制
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=120.0,  # 增加到120秒
            max_retries=3   # 最多重试3次
        )
        self.model_name = Config.EMBEDDING_MODEL
        self.vector_dimension = Config.EMBEDDING_DIM
        self.provider = Config.EMBEDDING_BINDING
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
        self.max_tokens = 8000  # 设置最大token限制
        
        ai_logger.log_ai_info(f"🧠 Embedding服务初始化 | 模型: {self.model_name} | 维度: {self.vector_dimension} | 提供商: {self.provider}")
    
    def get_embedding(self, text: str) -> List[float]:
        """获取单个文本的嵌入向量"""
        if not text.strip():
            raise ValueError("文本不能为空")
        
        # 检查token数量
        token_count = len(self.tokenizer.encode(text))
        if token_count > self.max_tokens:
            ai_logger.log_ai_warning(
                f"文本token数量过大: {token_count}, 将被截断到 {self.max_tokens}"
            )
            # 截断文本
            tokens = self.tokenizer.encode(text)[:self.max_tokens]
            text = self.tokenizer.decode(tokens)
        
        try:
            return self._get_openai_embedding(text)
        except Exception as e:
            ai_logger.log_ai_error(e, f"获取文本嵌入失败，文本长度: {len(text)}")
            raise
    
    def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """批量获取文本的嵌入向量"""
        if not texts:
            return []
        
        # 过滤空文本
        valid_texts = [text.strip() for text in texts if text.strip()]
        if not valid_texts:
            return []
        
        # 检查并截断过长的文本
        processed_texts = []
        for text in valid_texts:
            token_count = len(self.tokenizer.encode(text))
            if token_count > self.max_tokens:
                ai_logger.log_ai_warning(
                    f"文本token数量过大: {token_count}, 将被截断到 {self.max_tokens}"
                )
                tokens = self.tokenizer.encode(text)[:self.max_tokens]
                text = self.tokenizer.decode(tokens)
            processed_texts.append(text)
        
        try:
            # 对于大批量，分批处理
            if len(processed_texts) > 100:
                return self._get_embeddings_in_batches(processed_texts)
            else:
                return self._get_openai_embeddings(processed_texts)
        except Exception as e:
            ai_logger.log_ai_error(e, f"批量获取文本嵌入失败，文本数量: {len(processed_texts)}")
            raise
    
    def _get_embeddings_in_batches(self, texts: List[str], batch_size: int = 50) -> List[List[float]]:
        """分批处理大量文本的嵌入向量生成"""
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            ai_logger.log_ai_info(f"处理批次 {i//batch_size + 1}/{(len(texts) + batch_size - 1)//batch_size}")
            
            try:
                batch_embeddings = self._get_openai_embeddings(batch)
                all_embeddings.extend(batch_embeddings)
                
                # 批次间稍微延迟，避免API限流
                if i + batch_size < len(texts):
                    time.sleep(1)
                    
            except Exception as e:
                ai_logger.log_ai_error(e, f"批次处理失败: {i//batch_size + 1}")
                raise
        
        return all_embeddings
    
    def _get_openai_embedding(self, text: str) -> List[float]:
        """使用 OpenAI API 获取嵌入"""
        # 记录请求信息
        token_count = len(self.tokenizer.encode(text))
        ai_logger.log_ai_info(
            f"🧠 [EMBEDDING] 获取文本嵌入 | 模型: {self.model_name} | 维度: {self.vector_dimension} | Token数: {token_count} | 文本预览: {text[:200]}..."
        )
        
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                response = self.client.embeddings.create(
                    model=self.model_name,
                    input=text,
                    encoding_format="float"
                )
                
                embedding = response.data[0].embedding
                
                # 记录响应信息
                ai_logger.log_ai_response(
                    f"🧠 嵌入向量生成成功 | 维度: {len(embedding)} | 模型: {self.model_name}",
                    {"input_tokens": token_count, "output_tokens": 0, "vector_dimension": len(embedding)}
                )
                
                return embedding
                
            except Exception as e:
                if attempt < max_retries - 1:
                    ai_logger.log_ai_warning(f"嵌入请求失败，{retry_delay}秒后重试 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避
                else:
                    raise e
    
    def _get_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """批量使用 OpenAI API 获取嵌入"""
        # 计算总 token 数
        total_tokens = sum(len(self.tokenizer.encode(text)) for text in texts)
        
        ai_logger.log_ai_call(
            model=self.model_name,
            messages=[{"role": "user", "content": f"🧠 [BATCH_EMBEDDING] {len(texts)} texts | 模型: {self.model_name} | 维度: {self.vector_dimension}"}],
            params={"input_tokens": total_tokens, "batch_size": len(texts), "vector_dimension": self.vector_dimension}
        )
        
        max_retries = 3
        retry_delay = 5
        
        for attempt in range(max_retries):
            try:
                response = self.client.embeddings.create(
                    model=self.model_name,
                    input=texts,
                    encoding_format="float"
                )
                
                embeddings = [data.embedding for data in response.data]
                
                # 记录响应信息
                ai_logger.log_ai_response(
                    f"🧠 批量嵌入完成 | 向量数: {len(embeddings)} | 模型: {self.model_name} | 维度: {self.vector_dimension}",
                    {"input_tokens": total_tokens, "output_tokens": 0, "batch_size": len(texts), "vector_dimension": self.vector_dimension}
                )
                
                return embeddings
                
            except Exception as e:
                if attempt < max_retries - 1:
                    ai_logger.log_ai_warning(f"批量嵌入请求失败，{retry_delay}秒后重试 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # 指数退避
                else:
                    raise e


# 全局实例
_embedding_service = None


def get_embedding_service() -> EmbeddingService:
    """获取嵌入服务实例（单例模式）"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service