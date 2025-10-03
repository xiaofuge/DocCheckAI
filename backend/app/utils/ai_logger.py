"""
AI系统专用日志记录器 - 增强版
"""

import logging
import sys
import os
import json
from datetime import datetime
from typing import Any, Optional

# 确保logs目录存在
logs_dir = '/Users/fugexiao/01_WorkSpace/QAAI/logs'
os.makedirs(logs_dir, exist_ok=True)

# 配置日志格式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(os.path.join(logs_dir, 'qaai.log'), encoding='utf-8')
    ]
)

class AILogger:
    """AI系统专用日志记录器 - 增强版"""
    
    def __init__(self):
        self.logger = logging.getLogger("QAAI")
    
    def log_ai_info(self, message: str, extra_data: Optional[dict] = None):
        """记录AI系统信息"""
        log_msg = f"[AI] {message}"
        if extra_data:
            log_msg += f" | 额外数据: {extra_data}"
        self.logger.info(log_msg)
    
    def log_ai_error(self, error: Exception, context: str = "", extra_data: Optional[dict] = None):
        """记录AI系统错误"""
        log_msg = f"[AI ERROR] {context}: {str(error)}"
        if extra_data:
            log_msg += f" | 额外数据: {extra_data}"
        self.logger.error(log_msg, exc_info=True)
    
    def log_ai_warning(self, message: str, extra_data: Optional[dict] = None):
        """记录AI系统警告"""
        log_msg = f"[AI WARNING] {message}"
        if extra_data:
            log_msg += f" | 额外数据: {extra_data}"
        self.logger.warning(log_msg)
    
    def log_vector_operation(self, operation: str, details: dict):
        """记录向量操作"""
        self.log_ai_info(f"向量操作: {operation}", details)
    
    def log_compliance_check(self, manual_id: str, regulation_ids: list, result: dict):
        """记录合规检查"""
        self.log_ai_info(
            f"合规检查完成: 说明书={manual_id}, 法规数={len(regulation_ids)}",
            {"regulation_ids": regulation_ids, "result_summary": result}
        )
        
        # 记录详细的合规检查日志到专门的文件
        compliance_log_file = os.path.join(logs_dir, f'compliance_checks_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(compliance_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*100}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"说明书ID: {manual_id}\n")
                f.write(f"法规ID列表: {regulation_ids}\n")
                f.write(f"检查结果摘要: {json.dumps(result, ensure_ascii=False, indent=2)}\n")
                f.write(f"{'='*100}\n")
        except Exception as e:
            self.log_ai_error(e, "写入合规检查日志失败")
    
    def log_ai_request(self, model: str, messages: list, params: dict):
        """详细记录LLM请求参数"""
        # 记录到主日志
        self.log_ai_info(
            f"📤 LLM请求 | 模型: {model} | 消息数: {len(messages)} | 温度: {params.get('temperature', 'N/A')}"
        )
        
        # 记录详细参数到单独的文件
        request_log_file = os.path.join(logs_dir, f'llm_requests_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(request_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"模型: {model}\n")
                f.write(f"参数: {json.dumps(params, ensure_ascii=False, indent=2)}\n")
                f.write(f"消息内容:\n{json.dumps(messages, ensure_ascii=False, indent=2)}\n")
                f.write(f"{'='*80}\n")
        except Exception as e:
            self.log_ai_error(e, "写入LLM请求日志失败")
    
    # 兼容别名：部分模块调用 log_ai_call，这里作为 log_ai_request 的别名
    def log_ai_call(self, model: str, messages: list, params: dict):
        return self.log_ai_request(model=model, messages=messages, params=params)
    
    def log_ai_response(self, response_content: str, usage_data: Optional[dict] = None):
        """详细记录LLM响应结果"""
        # 记录到主日志（简要信息）
        content_preview = response_content[:100] + "..." if len(response_content) > 100 else response_content
        token_info = ""
        if usage_data:
            prompt_tokens = usage_data.get('prompt_tokens', 'N/A')
            completion_tokens = usage_data.get('completion_tokens', 'N/A')
            total_tokens = usage_data.get('total_tokens', 'N/A')
            token_info = f" | Token: {prompt_tokens}+{completion_tokens}={total_tokens}"
        
        self.log_ai_info(f"📥 LLM响应 | 长度: {len(response_content)} 字符{token_info} | 内容预览: {content_preview}")
        
        # 记录完整响应到单独的文件
        response_log_file = os.path.join(logs_dir, f'llm_responses_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(response_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                if usage_data:
                    f.write(f"Token使用情况: {json.dumps(usage_data, ensure_ascii=False, indent=2)}\n")
                f.write(f"响应内容:\n{response_content}\n")
                f.write(f"{'='*80}\n")
        except Exception as e:
            self.log_ai_error(e, "写入LLM响应日志失败")
    
    def log_parsing_result(self, raw_response: str, parsed_result: list):
        """记录响应解析结果"""
        parsing_success = len(parsed_result) > 0 or (len(parsed_result) == 0 and "issues" in raw_response)
        
        self.log_ai_info(
            f"🔍 响应解析 | 成功: {'✅' if parsing_success else '❌'} | 解析出问题数: {len(parsed_result)}"
        )
        
        # 记录解析详情到文件
        parsing_log_file = os.path.join(logs_dir, f'parsing_results_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(parsing_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*80}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"解析成功: {parsing_success}\n")
                f.write(f"原始响应:\n{raw_response}\n")
                f.write(f"解析结果:\n{json.dumps([issue.__dict__ if hasattr(issue, '__dict__') else str(issue) for issue in parsed_result], ensure_ascii=False, indent=2)}\n")
                f.write(f"{'='*80}\n")
        except Exception as e:
            self.log_ai_error(e, "写入解析结果日志失败")
    
    def log_rag_retrieval(self, manual_id: str, query_chunks: int, retrieved_count: int, regulation_ids: list, retrieval_details: dict):
        """记录RAG检索详情"""
        self.log_ai_info(f"🔎 RAG检索 | 说明书={manual_id} | 查询块数={query_chunks} | 检索结果={retrieved_count} | 目标法规数={len(regulation_ids)}")
        
        # 记录详细的RAG检索日志到专门的文件
        rag_log_file = os.path.join(logs_dir, f'rag_retrievals_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(rag_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*100}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"说明书ID: {manual_id}\n")
                f.write(f"目标法规ID: {regulation_ids}\n")
                f.write(f"查询块数: {query_chunks}\n")
                f.write(f"检索结果数: {retrieved_count}\n")
                f.write(f"检索详情: {json.dumps(retrieval_details, ensure_ascii=False, indent=2)}\n")
                f.write(f"{'='*100}\n")
        except Exception as e:
            self.log_ai_error(e, "写入RAG检索日志失败")
    
    def log_vector_search(self, query_preview: str, top_k: int, results: list, collection: str):
        """记录向量搜索的详细结果"""
        self.log_ai_info(f"🧮 向量搜索 | 查询: '{query_preview}' | Top-{top_k} | 集合: {collection} | 结果数: {len(results)}")
        
        # 记录详细的向量搜索结果
        vector_log_file = os.path.join(logs_dir, f'vector_searches_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(vector_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*120}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"查询内容: {query_preview}\n")
                f.write(f"集合名称: {collection}\n")
                f.write(f"Top-K: {top_k}\n")
                f.write(f"实际结果数: {len(results)}\n")
                f.write(f"\n📊 Top-{min(len(results), top_k)} 检索结果:\n")
                
                for i, result in enumerate(results[:top_k]):
                    f.write(f"\n--- 结果 #{i+1} (相似度: {result.get('similarity', 'N/A'):.4f}) ---\n")
                    metadata = result.get('metadata', {})
                    f.write(f"文档ID: {result.get('id', 'N/A')}\n")
                    f.write(f"法规ID: {metadata.get('regulation_id', 'N/A')}\n")
                    f.write(f"法规标题: {metadata.get('regulation_title', 'N/A')}\n")
                    f.write(f"分块索引: {metadata.get('chunk_index', 'N/A')}\n")
                    f.write(f"分块大小: {metadata.get('chunk_size', 'N/A')} 字符\n")
                    content = result.get('content', '')
                    content_preview = content[:200] + "..." if len(content) > 200 else content
                    f.write(f"内容预览: {content_preview}\n")
                
                f.write(f"\n{'='*120}\n")
        except Exception as e:
            self.log_ai_error(e, "写入向量搜索日志失败")
    
    def log_chunk_processing(self, document_id: str, chunk_count: int, chunk_details: list):
        """记录文档分块处理详情"""
        self.log_ai_info(f"📄 文档分块 | ID: {document_id} | 分块数: {chunk_count}")
        
        # 记录详细的分块信息
        chunk_log_file = os.path.join(logs_dir, f'document_chunks_{datetime.now().strftime("%Y%m%d")}.log')
        try:
            with open(chunk_log_file, 'a', encoding='utf-8') as f:
                f.write(f"\n{'='*100}\n")
                f.write(f"时间: {datetime.now().isoformat()}\n")
                f.write(f"文档ID: {document_id}\n")
                f.write(f"分块总数: {chunk_count}\n")
                
                for i, chunk_info in enumerate(chunk_details[:10]):  # 只记录前10个分块的详情
                    f.write(f"\n--- 分块 #{i+1} ---\n")
                    f.write(f"大小: {chunk_info.get('size', 'N/A')} 字符\n")
                    f.write(f"Token数: {chunk_info.get('tokens', 'N/A')}\n")
                    content = chunk_info.get('content', '')
                    content_preview = content[:150] + "..." if len(content) > 150 else content
                    f.write(f"内容: {content_preview}\n")
                
                if chunk_count > 10:
                    f.write(f"\n... 还有 {chunk_count - 10} 个分块未显示 ...\n")
                
                f.write(f"{'='*100}\n")
        except Exception as e:
            self.log_ai_error(e, "写入分块处理日志失败")

# 全局实例
ai_logger = AILogger()