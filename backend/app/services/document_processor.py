"""
文档处理服务
负责解析PDF文档并进行智能分块
"""

import os
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from io import BytesIO
import PyPDF2
import tiktoken

from ..utils.ai_logger import ai_logger

logger = logging.getLogger(__name__)

class DocumentChunk:
    """文档分块数据类"""
    
    def __init__(self, 
                 content: str,
                 metadata: Dict[str, Any] = None):
        self.content = content.strip()
        self.metadata = metadata or {}
        self.token_count = self._calculate_tokens()
    
    def _calculate_tokens(self) -> int:
        """计算分块的token数量"""
        try:
            encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(self.content))
        except:
            # 如果计算失败，使用字符数除以4作为近似值
            return len(self.content) // 4


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self,
                 chunk_size: int = 1000,
                 chunk_overlap: int = 200,
                 min_chunk_size: int = 100):
        """
        初始化文档处理器
        
        Args:
            chunk_size: 分块大小（token数）
            chunk_overlap: 分块重叠大小（token数）
            min_chunk_size: 最小分块大小（token数）
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        self.tokenizer = tiktoken.get_encoding("cl100k_base")
    
    def extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """
        从PDF内容中提取文本
        
        Args:
            pdf_content: PDF文件内容（字节）
            
        Returns:
            提取的文本内容
        """
        try:
            pdf_file = BytesIO(pdf_content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            
            text_content = ""
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    page_text = page.extract_text()
                    if page_text.strip():
                        # 添加页码信息
                        text_content += f"\n\n[页码 {page_num + 1}]\n"
                        text_content += page_text
                except Exception as e:
                    logger.warning(f"提取第 {page_num + 1} 页内容失败: {str(e)}")
                    continue
            
            if not text_content.strip():
                raise ValueError("PDF中没有提取到有效文本内容")
            
            # 清理文本
            cleaned_text = self._clean_text(text_content)
            
            logger.info(f"PDF文本提取成功，页数: {len(pdf_reader.pages)}, 字符数: {len(cleaned_text)}")
            ai_logger.log_ai_info(f"PDF文本提取: 页数 {len(pdf_reader.pages)}, 字符数 {len(cleaned_text)}")
            
            return cleaned_text
            
        except Exception as e:
            ai_logger.log_ai_error(e, "PDF文本提取失败")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        清理文本内容
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 统一换行符，保留段落边界
        text = text.replace('\r\n', '\n').replace('\r', '\n')

        # 移除特殊字符（保留中文、英文、数字、常见标点与换行）
        # 注意：这里保留 \n，不要使用 \s（会包含换行）来整体归一化
        text = re.sub(r'[^\u4e00-\u9fff\w \t\f\v\n\.,;:!?()[\]{}""''—\-/\\%@#$^&*+=<>|~`]', '', text)

        # 折叠行内空白为单个空格，但不改动换行符，以保留段落
        text = re.sub(r'[ \t\f\v]+', ' ', text)
        
        # 修复常见的OCR错误
        text = text.replace('〇', '0')
        text = text.replace('０', '0')
        text = text.replace('１', '1')
        text = text.replace('２', '2')
        text = text.replace('３', '3')
        text = text.replace('４', '4')
        text = text.replace('５', '5')
        text = text.replace('６', '6')
        text = text.replace('７', '7')
        text = text.replace('８', '8')
        text = text.replace('９', '9')
        
        # 规范化过多的空行：3个及以上换行为两个，保留段落分隔（双换行）
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()
    
    def split_text_into_chunks(self, 
                              text: str,
                              metadata: Dict[str, Any] = None) -> List[DocumentChunk]:
        """
        将文本分割成智能分块
        
        Args:
            text: 输入文本
            metadata: 基础元数据
            
        Returns:
            文档分块列表
        """
        try:
            if not text.strip():
                return []
            
            # 首先按段落分割
            paragraphs = self._split_by_paragraphs(text)
            
            # 然后进行智能分块
            chunks = self._create_smart_chunks(paragraphs, metadata or {})
            
            # 过滤太小的分块
            valid_chunks = [chunk for chunk in chunks 
                           if chunk.token_count >= self.min_chunk_size]
            
            logger.info(f"文本分块完成，原始段落: {len(paragraphs)}, 有效分块: {len(valid_chunks)}")
            ai_logger.log_ai_info(f"文本分块: 段落数 {len(paragraphs)}, 分块数 {len(valid_chunks)}")
            
            return valid_chunks
            
        except Exception as e:
            ai_logger.log_ai_error(e, "文本分块失败")
            raise
    
    def _split_by_paragraphs(self, text: str) -> List[str]:
        """按段落分割文本"""
        # 按双换行符分割段落
        paragraphs = re.split(r'\n\s*\n', text)
        
        # 清理空段落
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        return paragraphs
    
    def _create_smart_chunks(self, 
                            paragraphs: List[str],
                            base_metadata: Dict[str, Any]) -> List[DocumentChunk]:
        """
        创建智能分块
        
        Args:
            paragraphs: 段落列表
            base_metadata: 基础元数据
            
        Returns:
            文档分块列表
        """
        chunks = []
        current_chunk = ""
        current_tokens = 0
        
        for i, paragraph in enumerate(paragraphs):
            paragraph_tokens = len(self.tokenizer.encode(paragraph))
            
            # 如果单个段落就超过分块大小，需要进一步分割
            if paragraph_tokens > self.chunk_size:
                # 保存当前分块（如果有内容）
                if current_chunk.strip():
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "paragraph_start": i - len(current_chunk.split('\n\n')),
                        "paragraph_end": i - 1
                    })
                    chunks.append(DocumentChunk(current_chunk, chunk_metadata))
                
                # 分割大段落
                sub_chunks = self._split_large_paragraph(paragraph, base_metadata, i)
                chunks.extend(sub_chunks)
                
                # 重置当前分块
                current_chunk = ""
                current_tokens = 0
                
            # 如果添加这个段落会超过分块大小
            elif current_tokens + paragraph_tokens > self.chunk_size:
                # 保存当前分块
                if current_chunk.strip():
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "paragraph_start": i - len(current_chunk.split('\n\n')),
                        "paragraph_end": i - 1
                    })
                    chunks.append(DocumentChunk(current_chunk, chunk_metadata))
                
                # 开始新的分块（考虑重叠）
                if chunks and self.chunk_overlap > 0:
                    # 获取前一个分块的结尾部分作为重叠
                    overlap_text = self._get_overlap_text(chunks[-1].content)
                    current_chunk = overlap_text + "\n\n" + paragraph
                    current_tokens = (len(self.tokenizer.encode(overlap_text)) + 
                                    paragraph_tokens)
                else:
                    current_chunk = paragraph
                    current_tokens = paragraph_tokens
            else:
                # 添加到当前分块
                if current_chunk:
                    current_chunk += "\n\n" + paragraph
                else:
                    current_chunk = paragraph
                current_tokens += paragraph_tokens
        
        # 保存最后一个分块
        if current_chunk.strip():
            chunk_metadata = base_metadata.copy()
            chunk_metadata.update({
                "paragraph_start": len(paragraphs) - len(current_chunk.split('\n\n')),
                "paragraph_end": len(paragraphs) - 1
            })
            chunks.append(DocumentChunk(current_chunk, chunk_metadata))
        
        return chunks
    
    def _split_large_paragraph(self, 
                              paragraph: str,
                              base_metadata: Dict[str, Any],
                              paragraph_index: int) -> List[DocumentChunk]:
        """分割大段落"""
        chunks = []
        
        # 按句子分割
        sentences = re.split(r'[。！？.!?]', paragraph)
        sentences = [s.strip() + '。' for s in sentences if s.strip()]
        
        current_chunk = ""
        current_tokens = 0
        
        for sentence in sentences:
            encoded = self.tokenizer.encode(sentence)
            sentence_tokens = len(encoded)

            # 若单句已超过 chunk_size，按 token 窗口强制切分（带半重叠）
            if sentence_tokens > self.chunk_size:
                # 先落盘当前累积块
                if current_chunk.strip():
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "paragraph_index": paragraph_index,
                        "is_large_paragraph_split": True
                    })
                    chunks.append(DocumentChunk(current_chunk, chunk_metadata))
                    current_chunk = ""
                    current_tokens = 0

                hard_overlap = max(0, self.chunk_overlap // 2)
                start = 0
                while start < sentence_tokens:
                    end = min(start + self.chunk_size, sentence_tokens)
                    window_text = self.tokenizer.decode(encoded[start:end])
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "paragraph_index": paragraph_index,
                        "is_large_paragraph_split": True,
                        "hard_token_split": True
                    })
                    chunks.append(DocumentChunk(window_text, chunk_metadata))
                    if end == sentence_tokens:
                        break
                    # 下一个窗口带重叠
                    start = end - hard_overlap if end - hard_overlap > start else end
                continue

            # 正常累加到当前块
            if current_tokens + sentence_tokens > self.chunk_size:
                if current_chunk.strip():
                    chunk_metadata = base_metadata.copy()
                    chunk_metadata.update({
                        "paragraph_index": paragraph_index,
                        "is_large_paragraph_split": True
                    })
                    chunks.append(DocumentChunk(current_chunk, chunk_metadata))
                current_chunk = sentence
                current_tokens = sentence_tokens
            else:
                current_chunk += sentence
                current_tokens += sentence_tokens
        
        # 保存最后一个分块
        if current_chunk.strip():
            chunk_metadata = base_metadata.copy()
            chunk_metadata.update({
                "paragraph_index": paragraph_index,
                "is_large_paragraph_split": True
            })
            chunks.append(DocumentChunk(current_chunk, chunk_metadata))
        
        return chunks
    
    def _get_overlap_text(self, text: str) -> str:
        """获取重叠文本"""
        tokens = self.tokenizer.encode(text)
        if len(tokens) <= self.chunk_overlap:
            return text
        
        # 取最后 chunk_overlap 个 token
        overlap_tokens = tokens[-self.chunk_overlap:]
        overlap_text = self.tokenizer.decode(overlap_tokens)
        
        # 确保不在句子中间截断
        sentences = re.split(r'[。！？.!?]', overlap_text)
        if len(sentences) > 1:
            # 保留完整的句子
            return '。'.join(sentences[1:]) + '。'
        
        return overlap_text
    
    def process_pdf_file(self, 
                        pdf_content: bytes,
                        metadata: Dict[str, Any] = None) -> List[DocumentChunk]:
        """
        处理PDF文件，提取文本并分块
        
        Args:
            pdf_content: PDF文件内容
            metadata: 元数据
            
        Returns:
            文档分块列表
        """
        try:
            # 提取文本
            text = self.extract_text_from_pdf(pdf_content)
            
            # 分块
            chunks = self.split_text_into_chunks(text, metadata)
            
            logger.info(f"PDF文件处理完成，生成 {len(chunks)} 个分块")
            
            return chunks
            
        except Exception as e:
            ai_logger.log_ai_error(e, "PDF文件处理失败")
            raise
    
    def get_chunk_statistics(self, chunks: List[DocumentChunk]) -> Dict[str, Any]:
        """获取分块统计信息"""
        if not chunks:
            return {
                "total_chunks": 0,
                "total_tokens": 0,
                "total_characters": 0,
                "avg_tokens_per_chunk": 0,
                "avg_characters_per_chunk": 0,
                "min_tokens": 0,
                "max_tokens": 0
            }
        
        token_counts = [chunk.token_count for chunk in chunks]
        char_counts = [len(chunk.content) for chunk in chunks]
        
        return {
            "total_chunks": len(chunks),
            "total_tokens": sum(token_counts),
            "total_characters": sum(char_counts),
            "avg_tokens_per_chunk": sum(token_counts) // len(chunks),
            "avg_characters_per_chunk": sum(char_counts) // len(chunks),
            "min_tokens": min(token_counts),
            "max_tokens": max(token_counts),
            "chunk_size_setting": self.chunk_size,
            "chunk_overlap_setting": self.chunk_overlap
        }
    
    def extract_text(self, file_path: str) -> str:
        """
        从文件中提取文本内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            提取的文本内容
        """
        try:
            file_extension = os.path.splitext(file_path)[1].lower()
            
            if file_extension == '.pdf':
                with open(file_path, 'rb') as file:
                    pdf_content = file.read()
                return self.extract_text_from_pdf(pdf_content)
            elif file_extension in ['.docx', '.doc']:
                return self._extract_from_docx(file_path)
            elif file_extension == '.txt':
                return self._extract_from_txt(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {file_extension}")
                
        except Exception as e:
            ai_logger.log_ai_error(e, f"提取文件文本失败: {file_path}")
            raise
    
    def _extract_from_docx(self, file_path: str) -> str:
        """从DOCX文件中提取文本"""
        try:
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        except ImportError:
            raise ValueError("需要安装python-docx库来处理Word文档")
        except Exception as e:
            raise ValueError(f"处理Word文档失败: {str(e)}")
    
    def _extract_from_txt(self, file_path: str) -> str:
        """从TXT文件中提取文本"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            return content.strip()
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as file:
                    content = file.read()
                return content.strip()
            except:
                raise ValueError("无法解码文本文件，请确保文件编码为UTF-8或GBK")
        except Exception as e:
            raise ValueError(f"处理文本文件失败: {str(e)}")
    
    def split_text(self, text: str, metadata: Dict[str, Any] = None) -> List[str]:
        """
        将文本分割成块
        
        Args:
            text: 输入文本
            metadata: 元数据
            
        Returns:
            文本块列表
        """
        chunks = self.split_text_into_chunks(text, metadata)
        return [chunk.content for chunk in chunks]
    
    def preview_document_processing(self, file_path: str) -> Dict[str, Any]:
        """
        预览文档处理信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            处理预览信息
        """
        try:
            # 提取文本
            text = self.extract_text(file_path)
            
            # 计算基本信息
            text_length = len(text)
            estimated_tokens = len(self.tokenizer.encode(text))
            
            # 估算分块数量
            estimated_chunks = max(1, estimated_tokens // self.chunk_size)
            
            # 估算处理时间（基于文本长度和分块数量）
            estimated_processing_time = (estimated_chunks * 0.5) + (estimated_tokens / 1000 * 0.1)
            
            # 获取文件大小
            file_size = os.path.getsize(file_path)
            file_size_mb = file_size / (1024 * 1024)
            
            # 检查PDF页数（如果是PDF）
            page_count = None
            if file_path.lower().endswith('.pdf'):
                try:
                    with open(file_path, 'rb') as file:
                        pdf_content = file.read()
                    pdf_file = BytesIO(pdf_content)
                    pdf_reader = PyPDF2.PdfReader(pdf_file)
                    page_count = len(pdf_reader.pages)
                except:
                    page_count = None
            
            return {
                "file_size_mb": round(file_size_mb, 2),
                "text_length": text_length,
                "estimated_tokens": estimated_tokens,
                "estimated_chunks": estimated_chunks,
                "estimated_processing_time": round(estimated_processing_time, 1),
                "page_count": page_count,
                "chunk_size_setting": self.chunk_size,
                "chunk_overlap_setting": self.chunk_overlap
            }
            
        except Exception as e:
            ai_logger.log_ai_error(e, f"文档预览处理失败: {file_path}")
            raise ValueError(f"文档预览失败: {str(e)}")


# 全局文档处理器实例
document_processor = None

def get_document_processor() -> DocumentProcessor:
    """获取全局文档处理器实例"""
    global document_processor
    
    if document_processor is None:
        chunk_size = int(os.getenv('DOC_CHUNK_SIZE', '1000'))
        chunk_overlap = int(os.getenv('DOC_CHUNK_OVERLAP', '200'))
        min_chunk_size = int(os.getenv('DOC_MIN_CHUNK_SIZE', '100'))
        
        document_processor = DocumentProcessor(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            min_chunk_size=min_chunk_size
        )
        
        logger.info(f"初始化文档处理器: chunk_size={chunk_size}, overlap={chunk_overlap}")
    
    return document_processor

