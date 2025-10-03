"""
日志配置模块
提供统一的日志记录功能，包括控制台输出和文件记录
"""

import logging
import os
from datetime import datetime
from pathlib import Path
import json


class AILogger:
    """AI调用专用日志记录器"""
    
    def __init__(self, name: str = "AI_CALLS"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # 避免重复添加处理器
        if not self.logger.handlers:
            self._setup_handlers()
    
    def log_ai_info(self, message: str):
        """记录通用信息日志（用于流程性提示）"""
        self.logger.info(message)
    
    def log_ai_warning(self, message: str):
        """记录通用警告日志"""
        self.logger.warning(message)
    
    def _setup_handlers(self):
        """设置日志处理器"""
        # 创建日志目录
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        
        # 文件处理器
        log_file = log_dir / f"ai_calls_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        
        # 添加处理器
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
    def log_ai_request(self, model: str, messages: list, params: dict):
        """记录AI请求"""
        self.logger.info("=" * 80)
        self.logger.info("🤖 AI模型调用开始")
        self.logger.info(f"📋 模型: {model}")
        self.logger.info(f"⚙️ 参数: {json.dumps(params, indent=2, ensure_ascii=False)}")
        
        self.logger.info("💬 发送的消息:")
        for i, message in enumerate(messages, 1):
            role = message.get('role', 'unknown')
            content = message.get('content', '')
            self.logger.info(f"   [{i}] {role.upper()}:")
            
            # 如果内容太长，截断显示
            if len(content) > 2000:
                self.logger.info(f"       {content[:1000]}")
                self.logger.info("       ... [内容过长，已截断] ...")
                self.logger.info(f"       {content[-1000:]}")
            else:
                self.logger.info(f"       {content}")
        
        self.logger.info("-" * 80)
    
    def log_ai_response(self, response_content: str, usage: dict = None):
        """记录AI响应"""
        self.logger.info("🎯 AI模型响应:")
        
        # 如果响应太长，截断显示
        if len(response_content) > 3000:
            self.logger.info(f"   {response_content[:1500]}")
            self.logger.info("   ... [响应过长，已截断] ...")
            self.logger.info(f"   {response_content[-1500:]}")
        else:
            self.logger.info(f"   {response_content}")
        
        if usage:
            self.logger.info(f"📊 Token使用情况: {json.dumps(usage, indent=2, ensure_ascii=False)}")
        
        self.logger.info("✅ AI模型调用完成")
        self.logger.info("=" * 80)
    
    def log_ai_error(self, error: Exception, context: str = ""):
        """记录AI调用错误"""
        self.logger.error("❌ AI模型调用失败")
        if context:
            self.logger.error(f"📍 上下文: {context}")
        self.logger.error(f"🚨 错误信息: {str(error)}")
        self.logger.error("=" * 80)
    
    def log_parsing_result(self, raw_response: str, parsed_issues: list):
        """记录响应解析结果"""
        self.logger.info("🔍 响应解析结果:")
        self.logger.info(f"   原始响应长度: {len(raw_response)} 字符")
        self.logger.info(f"   解析出的问题数量: {len(parsed_issues)}")
        
        for i, issue in enumerate(parsed_issues, 1):
            self.logger.info(f"   [{i}] {issue.level.upper()} - {issue.category}")
            self.logger.info(f"       描述: {issue.description[:100]}{'...' if len(issue.description) > 100 else ''}")
            self.logger.info(f"       法规: {issue.regulation_reference}")
    
    def log_rag_retrieval(self, manual_id: str, query_chunks: int, retrieved_count: int, regulation_ids: list, retrieval_details: dict):
        """记录RAG检索详情"""
        self.logger.info(f"🔎 RAG检索 | 说明书={manual_id} | 查询块数={query_chunks} | 检索结果={retrieved_count} | 目标法规数={len(regulation_ids)}")
        
        # 记录详细的RAG检索日志到专门的文件
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        rag_log_file = log_dir / f'rag_retrievals_{datetime.now().strftime("%Y%m%d")}.log'
        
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
            self.logger.error(f"写入RAG检索日志失败: {str(e)}")


# 创建全局日志记录器实例
ai_logger = AILogger()


