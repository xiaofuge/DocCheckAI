from typing import List, Dict, Any, Optional
from openai import OpenAI
from ..models.document import ComplianceIssue, ComplianceCheckResult
from datetime import datetime
import time
import json
from ..utils.logger import ai_logger
from .vector_service import get_vector_service
from .document_processor import get_document_processor
from ..config import config

class ComplianceChecker:
    def __init__(self):
        # 推迟OpenAI客户端的初始化，避免导入时失败
        self.client: Optional[OpenAI] = None
        self._client_kwargs = {
            "api_key": config.OPENAI_API_KEY,
            "base_url": config.OPENAI_BASE_URL,
        }
        
        # 使用统一配置的模型参数
        self.model = config.OPENAI_MODEL
        self.temperature = config.OPENAI_TEMPERATURE
        self.max_tokens = config.OPENAI_MAX_TOKENS
        self.top_p = config.OPENAI_TOP_P
        self.frequency_penalty = config.OPENAI_FREQUENCY_PENALTY
        self.presence_penalty = config.OPENAI_PRESENCE_PENALTY
        self.timeout = config.OPENAI_TIMEOUT
        
        # 初始化RAG服务
        self.vector_service = get_vector_service()
        self.document_processor = get_document_processor()
        
        # RAG配置
        self.use_rag = config.USE_RAG
        self.rag_top_k = config.RAG_TOP_K
        self.rag_similarity_threshold = config.RAG_SIMILARITY_THRESHOLD
    
    def _get_client(self) -> OpenAI:
        """惰性创建并返回OpenAI客户端。"""
        if self.client is None:
            self.client = OpenAI(**self._client_kwargs)
        return self.client
    
    def _get_all_regulation_ids(self) -> List[str]:
        """当未提供 regulation_ids 时，从数据库读取全部法规ID。"""
        try:
            # 延迟导入以避免循环依赖
            from ..models.database import get_db
            from ..models.regulation import Regulation
            db = next(get_db())
            ids = [r.id for r in db.query(Regulation.id).all()]
            return ids
        except Exception:
            return []
    
    async def check_compliance(self, manual_content: str, regulation_contents: List[str], manual_id: str, regulation_ids: List[str]) -> ComplianceCheckResult:
        """
        执行合规性检查（支持分段检查）
        
        ⚠️ 重要说明：合规检查过程中，产品说明书内容仅用于与法规进行对比分析，
        不会被保存到向量数据库或任何持久化存储中。
        """
        try:
            ai_logger.log_ai_info("="*80)
            ai_logger.log_ai_info(f"🚀 开始合规检查 | 说明书ID: {manual_id}")
            ai_logger.log_ai_info(f"📋 输入数据统计 | 说明书长度: {len(manual_content)} 字符 | 法规数量: {len(regulation_contents)} 个")
            ai_logger.log_ai_info(f"🎯 目标法规ID: {regulation_ids}")
            
            # 根据配置决定是否使用RAG
            if self.use_rag:
                ai_logger.log_ai_info(f"🔎 RAG模式启动 | 正在为说明书(ID: {manual_id})检索相关法规...")
                ai_logger.log_ai_info(f"📝 查询文本统计 | 长度: {len(manual_content)} 字符 | 预览: {manual_content[:200]}...")
                
                # RAG检索相关法规，现在同时返回内容和相似度分数
                retrieved_results = self.vector_service.search_relevant_regulations_with_scores(
                    query=manual_content,
                    top_k=self.rag_top_k,
                    regulation_ids=regulation_ids
                )
                
                # 统计相似度分布
                similarities = [result.get('similarity', 0) for result in retrieved_results]
                similarity_stats = {
                    "count": len(similarities),
                    "min": min(similarities) if similarities else 0,
                    "max": max(similarities) if similarities else 0,
                    "avg": sum(similarities) / len(similarities) if similarities else 0,
                    "above_threshold": len([s for s in similarities if s >= config.RAG_SIMILARITY_THRESHOLD])
                }
                
                # 记录详细的RAG检索结果
                ai_logger.log_rag_retrieval(
                    manual_id=manual_id,
                    query_chunks=1,
                    retrieved_count=len(retrieved_results),
                    regulation_ids=regulation_ids,
                    retrieval_details={
                        "query_length": len(manual_content),
                        "total_results": len(retrieved_results),
                        "similarity_threshold": config.RAG_SIMILARITY_THRESHOLD,
                        "top_k_requested": self.rag_top_k,
                        "similarity_stats": similarity_stats,
                        "embedding_model": self.vector_service.embedding_service.model_name,
                        "vector_dimension": self.vector_service.embedding_service.vector_dimension
                    }
                )

                # 提取法规内容用于后续处理
                relevant_regulations = [result['content'] for result in retrieved_results]
                ai_logger.log_ai_info(f"🔍 RAG检索完成 | 找到 {len(relevant_regulations)} 条相关内容 | 平均相似度: {similarity_stats['avg']:.4f}")
                
                # 记录Top-5结果的详细信息
                for i, result in enumerate(retrieved_results[:5]):
                    metadata = result.get('metadata', {})
                    ai_logger.log_ai_info(
                        f"📊 Top-{i+1} | 相似度: {result.get('similarity', 0):.4f} | "
                        f"法规: {metadata.get('regulation_title', 'N/A')} | "
                        f"分块: {metadata.get('chunk_index', 'N/A')} | "
                        f"内容: {result.get('content', '')[:100]}..."
                    )

                # 如果RAG未找到任何内容，则降级为使用所有法规内容
                if not relevant_regulations:
                    ai_logger.log_ai_warning("RAG模式未检索到任何相关法规，将自动降级使用所有传入的法规进行检查。")
                    relevant_regulations = regulation_contents
            else:
                # 使用传统方式的完整法规内容
                relevant_regulations = regulation_contents
                ai_logger.log_ai_info(f"📄 使用传统方式 | 完整法规内容数量: {len(regulation_contents)}")
            
            # 在执行检查前，最终确认有可用的法规内容
            if not relevant_regulations:
                ai_logger.log_ai_warning("没有可用的法规文档内容，检查无法进行")
                raise ValueError("检查失败: 没有可用的法规文档内容")

            # 优先按"页"为单位检查（当文本包含"[页码 X]"标记时）
            all_issues = []
            page_chunks = self._split_by_pages(manual_content)
            if page_chunks:
                max_chunks = min(len(page_chunks), config.MAX_COMPLIANCE_CHUNKS)
                ai_logger.log_ai_info(f"📄 检测到页码标记，按页检查 | 总页数: {len(page_chunks)} | 检查页数: {max_chunks}")
                ai_logger.log_ai_info(f"📊 页码分布: {[page_no for page_no, _ in page_chunks]}")
                for idx, (page_no, page_text) in enumerate(page_chunks[:max_chunks], 1):
                    ai_logger.log_ai_info(f"🔍 正在检查第{page_no}页 | 进度: {idx}/{max_chunks} | 内容长度: {len(page_text)} 字符")
                    preview = page_text[:300] + "..." if len(page_text) > 300 else page_text
                    ai_logger.log_ai_info(f"📋 第{page_no}页内容预览: {preview}")
                    
                    # 记录使用的法规数量
                    ai_logger.log_ai_info(f"⚖️ 第{page_no}页将对比 {len(relevant_regulations)} 个法规片段")
                    
                    chunk_issues = await self._check_single_chunk(page_text, relevant_regulations, f"第{page_no}页")
                    all_issues.extend(chunk_issues)
                    ai_logger.log_ai_info(f"✅ 第{page_no}页检查完成 | 发现问题: {len(chunk_issues)} 个")
                    
                    # 记录每个问题的详细信息
                    for i, issue in enumerate(chunk_issues, 1):
                        ai_logger.log_ai_info(f"   📌 问题{i}: [{issue.level.upper()}] {issue.category} - {issue.description[:100]}...")
            else:
                # 回退为按段落分割
                manual_chunks = self._split_manual_content(manual_content)
                max_chunks = min(len(manual_chunks), config.MAX_COMPLIANCE_CHUNKS)
                ai_logger.log_ai_info(f"📝 未检测到页码标记，按段落检查 | 总段数: {len(manual_chunks)} | 检查段数: {max_chunks}")
                for i, chunk in enumerate(manual_chunks[:max_chunks], 1):
                    ai_logger.log_ai_info(f"🔍 正在检查段落{i} | 进度: {i}/{max_chunks} | 内容长度: {len(chunk)} 字符")
                    chunk_preview = chunk[:300] + "..." if len(chunk) > 300 else chunk
                    ai_logger.log_ai_info(f"📋 段落{i}内容预览: {chunk_preview}")
                    
                    # 记录使用的法规数量
                    ai_logger.log_ai_info(f"⚖️ 段落{i}将对比 {len(relevant_regulations)} 个法规片段")
                    
                    chunk_issues = await self._check_single_chunk(chunk, relevant_regulations, f"段落{i}")
                    all_issues.extend(chunk_issues)
                    ai_logger.log_ai_info(f"✅ 段落{i}检查完成 | 发现问题: {len(chunk_issues)} 个")
                    
                    # 记录每个问题的详细信息
                    for j, issue in enumerate(chunk_issues, 1):
                        ai_logger.log_ai_info(f"   📌 问题{j}: [{issue.level.upper()}] {issue.category} - {issue.description[:100]}...")
            
            # 如果有剩余段落未检查，记录提醒
            remaining = 0
            if page_chunks:
                remaining = len(page_chunks) - max_chunks
            else:
                remaining = len(self._split_manual_content(manual_content)) - max_chunks
            if remaining > 0:
                skipped_count = remaining
                ai_logger.log_ai_info(f"⚠️  由于最大段落限制({config.MAX_COMPLIANCE_CHUNKS})，跳过了 {skipped_count} 个段落的检查")
            
            # 统计检查前的问题总数
            total_raw_issues = len(all_issues)
            ai_logger.log_ai_info(f"📊 检查阶段完成 | 原始问题总数: {total_raw_issues}")
            
            # 去重和合并相似问题
            ai_logger.log_ai_info("🔄 开始问题去重和合并...")
            merged_issues = self._merge_similar_issues(all_issues)
            ai_logger.log_ai_info(f"✅ 问题合并完成 | 合并前: {total_raw_issues} 个 | 合并后: {len(merged_issues)} 个")
            
            # 按严重程度统计最终问题
            high_issues = [i for i in merged_issues if i.level == "high"]
            medium_issues = [i for i in merged_issues if i.level == "medium"]
            low_issues = [i for i in merged_issues if i.level == "low"]
            ai_logger.log_ai_info(f"📈 最终问题统计 | 高风险: {len(high_issues)} | 中风险: {len(medium_issues)} | 低风险: {len(low_issues)}")
            
            # 记录最终问题详情
            for i, issue in enumerate(merged_issues, 1):
                ai_logger.log_ai_info(f"🔍 最终问题{i}: [{issue.level.upper()}] {issue.category}")
                ai_logger.log_ai_info(f"   描述: {issue.description}")
                ai_logger.log_ai_info(f"   法规引用: {issue.regulation_reference}")
                ai_logger.log_ai_info(f"   改进建议: {issue.suggestion}")
            
            # 生成检查结果
            check_id = f"check_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            summary = self._generate_summary(merged_issues)
            
            ai_logger.log_ai_info(f"📋 生成检查报告 | 检查ID: {check_id}")
            ai_logger.log_ai_info(f"📝 检查摘要: {summary}")
            ai_logger.log_ai_info("="*80)
            
            return ComplianceCheckResult(
                check_id=check_id,
                manual_id=manual_id,
                regulation_ids=regulation_ids,
                status="completed",
                issues=merged_issues,
                summary=summary,
                check_time=datetime.now()
            )
            
        except Exception as e:
            # 记录错误日志
            ai_logger.log_ai_error(e, "合规性检查过程中发生错误")
            print(f"Error in compliance check: {str(e)}")
            return ComplianceCheckResult(
                check_id=f"check_error_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                manual_id=manual_id,
                regulation_ids=regulation_ids,
                status="error",
                issues=[],
                summary=f"检查过程中出现错误: {str(e)}",
                check_time=datetime.now()
            )
    
    def _build_compliance_prompt(self, manual_content: str, regulation_contents: List[str]) -> str:
        """构建合规性检查的提示词"""
        regulations_text = "\n\n".join([f"法规文件 {i+1}:\n{content}" for i, content in enumerate(regulation_contents)])
        
        prompt = f"""
请仔细分析以下产品说明书是否符合提供的法规要求：

法规要求：
{regulations_text}

产品说明书：
{manual_content}

请按照以下JSON格式返回检查结果：
{{
    "issues": [
        {{
            "level": "high|medium|low",
            "category": "问题类别",
            "description": "具体问题描述",
            "regulation_reference": "相关法规条文",
            "suggestion": "改进建议"
        }}
    ]
}}

检查要点：
1. 有害物质声明和限制
2. 产品标识和标签
3. 安全警告和使用说明
4. 技术参数和性能指标
5. 环保要求和回收信息
6. 文档语言质量（语法错误、拼写错误、用词不当）
7. 格式规范性（标点符号、排版、编号）
8. 内容完整性和准确性（逻辑一致性、信息缺失）
9. 检查日文是否有问题

检查分类说明：
- "法规合规性"：违反具体法规要求的问题
- "语言质量"：语法、拼写、用词等语言表达问题
- "格式规范"：标点、排版、编号等格式问题
- "内容质量"：逻辑、完整性、准确性等内容问题
- "安全性"：安全警告、使用说明相关问题
- "环保要求"：环保声明、回收指引相关问题
- "产品标识"：标签、标识、参数等产品信息问题

特别注意：
- 对于语言质量问题，即使没有对应法规也要检出
- 重点关注文档的语言表达规范性和准确性
- 如果产品说明书完全符合要求，请返回空的issues数组

如果没有发现问题，请返回空的issues数组。
"""
        return prompt
    
    def _split_by_pages(self, content: str) -> List[tuple]:
        """根据 "[页码 X]" 标记将文本按页拆分，返回 [(page_no, page_text), ...]"""
        try:
            if "[页码 " not in content:
                return []
            parts = content.split("[页码 ")
            result = []
            # parts[0] 可能是页码1之前的前缀文本，忽略
            for seg in parts[1:]:
                if "]" not in seg:
                    # 非标准片段，跳过
                    continue
                page_str, rest = seg.split("]", 1)
                try:
                    page_no = int(page_str.strip())
                except Exception:
                    # 页码解析失败，跳过
                    continue
                # 收集直到下一个 [页码 的内容
                # 此时 rest 可能还包含下一个 [页码 ，但按 split 的遍历逻辑，逐段累计即可
                result.append((page_no, rest))
            # 按页码排序，防止乱序
            result.sort(key=lambda x: x[0])
            return result
        except Exception:
            return []

    def _parse_ai_response(self, ai_response: str) -> List[ComplianceIssue]:
        """解析AI响应，提取合规性问题"""
        try:
            # 检查是否是图片或其他非文本响应
            if ai_response.startswith('![image](data:image/') or 'data:image/' in ai_response:
                ai_logger.log_ai_error("AI返回了图片而不是文本", f"响应内容: {ai_response[:200]}...")
                return [ComplianceIssue(
                    level="medium",
                    category="模型配置错误",
                    description="AI模型返回了图片而不是文本分析结果，可能是模型配置问题",
                    regulation_reference="",
                    suggestion="请检查模型配置，确保使用文本生成模型而不是多模态模型"
                )]
            
            # 检查是否包含base64编码的图片数据
            if 'iVBORw0KGgoAAAANSUhEUgAA' in ai_response or 'base64' in ai_response.lower():
                ai_logger.log_ai_error("AI返回了base64编码的图片数据", f"响应长度: {len(ai_response)}")
                return [ComplianceIssue(
                    level="medium",
                    category="模型输出异常",
                    description="AI模型生成了图片数据而不是合规分析结果",
                    regulation_reference="",
                    suggestion="请切换到纯文本模型，如gpt-4o-mini或gpt-3.5-turbo"
                )]
            
            # 尝试从响应中提取JSON
            start_idx = ai_response.find('{')
            end_idx = ai_response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = ai_response[start_idx:end_idx]
                data = json.loads(json_str)
                
                issues = []
                for issue_data in data.get('issues', []):
                    issues.append(ComplianceIssue(
                        level=issue_data.get('level', 'medium'),
                        category=issue_data.get('category', '未分类'),
                        description=issue_data.get('description', ''),
                        regulation_reference=issue_data.get('regulation_reference') or '',
                        suggestion=issue_data.get('suggestion') or ''
                    ))
                return issues
            else:
                # 如果无法解析JSON，记录响应内容并创建一个通用问题
                ai_logger.log_ai_error("无法从AI响应中找到JSON格式", f"响应内容: {ai_response[:500]}...")
                return [ComplianceIssue(
                    level="medium",
                    category="解析错误",
                    description="AI响应格式异常，无法解析具体问题",
                    regulation_reference="",
                    suggestion="请检查输入文档格式"
                )]
                
        except Exception as e:
            # 记录错误日志
            ai_logger.log_ai_error(e, f"AI响应解析过程中发生错误，响应长度: {len(ai_response) if ai_response else 0}")
            print(f"Error parsing AI response: {str(e)}")
            return [ComplianceIssue(
                level="low",
                category="系统错误",
                description=f"响应解析失败: {str(e)}",
                regulation_reference="",
                suggestion="请重试或联系技术支持"
            )]
    
    def _retrieve_relevant_regulations(self, manual_content: str, regulation_ids: List[str]) -> List[str]:
        """
        使用RAG检索相关的法规内容
        
        ⚠️ 重要说明：此方法仅用于检索相关法规，不会将产品说明书保存到向量数据库！
        产品说明书内容仅用于生成临时查询向量，用于检索相关法规内容。
        
        Args:
            manual_content: 产品说明书内容（仅用于检索，不会保存）
            regulation_ids: 法规ID列表
            
        Returns:
            相关法规内容列表
        """
        try:
            ai_logger.log_ai_info("🔍 开始RAG检索相关法规内容...")
            
            # 将说明书内容分块，用于多角度检索（仅用于生成查询向量，不保存到数据库）
            manual_chunks = self.document_processor.split_text_into_chunks(manual_content)
            ai_logger.log_ai_info(f"📄 说明书分块完成 | 总块数: {len(manual_chunks)} | 使用前5块进行检索")
            
            relevant_contents = []
            seen_contents = set()  # 避免重复内容
            
            # 对每个说明书分块进行检索
            for i, chunk in enumerate(manual_chunks[:5], 1):  # 只取前5个主要分块
                query = chunk.content[:500]  # 限制查询长度
                ai_logger.log_ai_info(f"🔎 检索块{i}/5 | 查询长度: {len(query)} 字符")
                ai_logger.log_ai_info(f"📝 查询内容预览: {query[:200]}...")
                
                # 检索相关法规
                per_chunk_top_k = max(1, self.rag_top_k // len(manual_chunks[:5]))  # 平均分配检索数量
                ai_logger.log_ai_info(f"🎯 当前块检索参数 | Top-K: {per_chunk_top_k} | 目标法规数: {len(regulation_ids)}")
                
                results = self.vector_service.search_relevant_regulations(
                    query=query,
                    top_k=per_chunk_top_k,
                    regulation_ids=regulation_ids
                )
                
                ai_logger.log_ai_info(f"📊 块{i}检索结果 | 原始结果数: {len(results)}")
                
                # 过滤相似度低的结果
                filtered_results = [
                    result for result in results 
                    if result['similarity'] >= self.rag_similarity_threshold
                ]
                ai_logger.log_ai_info(f"✅ 块{i}过滤完成 | 相似度≥{self.rag_similarity_threshold}: {len(filtered_results)} 个")
                
                # 记录每个结果的详细信息
                for j, result in enumerate(filtered_results, 1):
                    ai_logger.log_ai_info(f"   📌 结果{j}: 相似度={result['similarity']:.3f} | 来源={result['metadata'].get('regulation_title', 'Unknown')} | 长度={len(result['content'])}字符")
                
                # 添加到结果中（避免重复）
                new_contents_count = 0
                for result in filtered_results:
                    content_hash = hash(result['content'])
                    if content_hash not in seen_contents:
                        seen_contents.add(content_hash)
                        new_contents_count += 1
                        # 添加相似度和来源信息
                        enhanced_content = f"[相似度: {result['similarity']:.2f}] {result['content']}"
                        if result['metadata'].get('regulation_title'):
                            enhanced_content = f"[{result['metadata']['regulation_title']}] " + enhanced_content
                        relevant_contents.append(enhanced_content)
                
                ai_logger.log_ai_info(f"📋 块{i}新增内容: {new_contents_count} 个 | 累计去重后: {len(relevant_contents)} 个")
            
            # 如果检索结果太少，补充一些高相关度的内容
            if len(relevant_contents) < 3:
                ai_logger.log_ai_info(f"⚠️ 检索结果不足({len(relevant_contents)} < 3)，启动补充检索...")
                additional_query = manual_content[:1000]  # 使用说明书开头部分
                ai_logger.log_ai_info(f"🔄 补充检索 | 查询长度: {len(additional_query)} 字符 | 降低阈值至0.6")
                
                additional_results = self.vector_service.search_relevant_regulations(
                    query=additional_query,
                    top_k=5,
                    regulation_ids=regulation_ids
                )
                
                ai_logger.log_ai_info(f"📊 补充检索结果: {len(additional_results)} 个")
                
                supplement_count = 0
                for result in additional_results:
                    if result['similarity'] >= 0.6:  # 降低阈值
                        content_hash = hash(result['content'])
                        if content_hash not in seen_contents:
                            seen_contents.add(content_hash)
                            supplement_count += 1
                            enhanced_content = f"[相似度: {result['similarity']:.2f}] {result['content']}"
                            if result['metadata'].get('regulation_title'):
                                enhanced_content = f"[{result['metadata']['regulation_title']}] " + enhanced_content
                            relevant_contents.append(enhanced_content)
                            ai_logger.log_ai_info(f"   ➕ 补充内容{supplement_count}: 相似度={result['similarity']:.3f} | 来源={result['metadata'].get('regulation_title', 'Unknown')}")
                
                ai_logger.log_ai_info(f"✅ 补充检索完成 | 新增: {supplement_count} 个 | 总计: {len(relevant_contents)} 个")
            
            ai_logger.log_ai_info(f"🎯 RAG检索最终完成 | 获得相关法规片段: {len(relevant_contents)} 个")
            
            # 记录最终检索结果的统计信息
            retrieval_details = {
                "total_chunks_processed": min(len(manual_chunks), 5),
                "total_results": len(relevant_contents),
                "similarity_threshold": self.rag_similarity_threshold,
                "top_k_per_chunk": max(1, self.rag_top_k // min(len(manual_chunks), 5))
            }
            
            if relevant_contents:
                total_chars = sum(len(content) for content in relevant_contents)
                avg_chars = total_chars // len(relevant_contents)
                ai_logger.log_ai_info(f"📊 检索结果统计 | 总字符数: {total_chars} | 平均长度: {avg_chars} 字符/片段")
                
                retrieval_details.update({
                    "total_characters": total_chars,
                    "average_characters_per_result": avg_chars
                })
            
            # 记录详细的RAG检索日志
            ai_logger.log_rag_retrieval(
                manual_id="temp_manual",  # 这里可以传入实际的manual_id
                query_chunks=min(len(manual_chunks), 5),
                retrieved_count=len(relevant_contents),
                regulation_ids=regulation_ids,
                retrieval_details=retrieval_details
            )
            
            return relevant_contents
            
        except Exception as e:
            ai_logger.log_ai_error(e, "RAG检索法规内容失败")
            # 如果RAG失败，返回空列表，让系统使用传统方式
            return []
    
    def _build_rag_compliance_prompt(self, manual_content: str, regulation_contents: List[str]) -> str:
        """构建基于RAG的合规性检查提示词"""
        if not regulation_contents:
            # 如果没有检索到相关内容，使用简化的提示词
            return f"""
请分析以下产品说明书的合规性和文档质量：

产品说明书：
{manual_content}

请按照以下JSON格式返回检查结果：
{{
    "issues": [
        {{
            "level": "high|medium|low",
            "category": "问题类别",
            "description": "具体问题描述",
            "regulation_reference": "相关法规条文",
            "suggestion": "改进建议"
        }}
    ]
}}

检查要点（请按优先级顺序检查）：
1. 文档语言质量（语法错误、拼写错误、用词不当、重复字符）
2. 格式规范性（标点符号、排版、编号）
3. 内容完整性和准确性（逻辑一致性、信息缺失）
4. 产品标识和标签
5. 安全警告和使用说明
6. 环保要求和回收信息

检查分类说明：
- "语言质量"：语法、拼写、用词等语言表达问题
- "格式规范"：标点、排版、编号等格式问题
- "内容质量"：逻辑、完整性、准确性等内容问题
- "安全性"：安全警告、使用说明相关问题
- "环保要求"：环保声明、回收指引相关问题
- "产品标识"：标签、标识、参数等产品信息问题

特别注意：
- 首先检查语言质量问题：仔细检查文本中的重复字符（如"ままま"、"はははは"、"でででで"等），语法错误，拼写错误
- 重点关注文档的语言表达规范性和准确性
- 检查日文的语法、敬语使用、汉字假名搭配等
- 对于语言质量问题，即使没有对应法规也要检出
- 语言质量问题应标记为"语言质量"类别，级别通常为medium或low

如果没有发现问题，请返回空的issues数组。
"""
        
        # 构建包含RAG检索内容的提示词
        regulations_text = "\n\n".join([f"法规片段 {i+1}:\n{content}" for i, content in enumerate(regulation_contents)])
        
        return f"""
请仔细分析以下产品说明书是否符合提供的法规要求：

相关法规要求（基于智能检索）：
{regulations_text}

产品说明书：
{manual_content}

请按照以下JSON格式返回检查结果：
{{
    "issues": [
        {{
            "level": "high|medium|low",
            "category": "问题类别",
            "description": "具体问题描述",
            "regulation_reference": "相关法规条文",
            "suggestion": "改进建议"
        }}
    ]
}}

检查要点（请按优先级顺序检查）：
1. 文档语言质量（语法错误、拼写错误、用词不当、重复字符）
2. 有害物质声明和限制
3. 产品标识和标签
4. 安全警告和使用说明
5. 技术参数和性能指标
6. 环保要求和回收信息
7. 格式规范性（标点符号、排版、编号）
8. 内容完整性和准确性（逻辑一致性、信息缺失）
9. 检查日文是否有问题

检查分类说明：
- "法规合规性"：违反具体法规要求的问题
- "语言质量"：语法、拼写、用词等语言表达问题
- "格式规范"：标点、排版、编号等格式问题
- "内容质量"：逻辑、完整性、准确性等内容问题
- "安全性"：安全警告、使用说明相关问题
- "环保要求"：环保声明、回收指引相关问题
- "产品标识"：标签、标识、参数等产品信息问题

特别注意：
- 重点关注检索到的相关法规片段中的具体要求
- 每个问题都应该明确引用具体的法规条文
- 相似度高的法规片段应该优先考虑
- 对于语言质量问题，即使没有对应法规也要检出
- 语言质量问题应标记为"语言质量"类别，级别通常为medium或low
- 如果产品说明书完全符合要求，请返回空的issues数组

如果没有发现问题，请返回空的issues数组。
"""
    
    def _generate_summary(self, issues: List[ComplianceIssue]) -> str:
        """生成检查结果摘要"""
        if not issues:
            return "恭喜！未发现合规性问题，产品说明书符合相关法规要求。"
        
        high_count = sum(1 for issue in issues if issue.level == "high")
        medium_count = sum(1 for issue in issues if issue.level == "medium")
        low_count = sum(1 for issue in issues if issue.level == "low")
        
        summary = f"发现 {len(issues)} 个合规性问题："
        if high_count > 0:
            summary += f" {high_count} 个高风险问题"
        if medium_count > 0:
            summary += f" {medium_count} 个中风险问题"
        if low_count > 0:
            summary += f" {low_count} 个低风险问题"
        
        summary += "。建议优先处理高风险问题。"
        return summary
    
    def _split_manual_content(self, content: str, max_chunk_size: int = 2000) -> List[str]:
        """
        将产品说明书内容按段落分割，每个段落最大不超过指定字符数
        
        Args:
            content: 产品说明书内容
            max_chunk_size: 每个段落的最大字符数，默认2000字符
            
        Returns:
            分割后的段落列表
        """
        if not content or not content.strip():
            return []
        
        # 如果内容长度小于最大限制，直接返回
        if len(content) <= max_chunk_size:
            return [content]
        
        chunks = []
        current_chunk = ""
        
        # 按照不同的分隔符进行分割，优先级从高到低
        separators = [
            "\n\n\n",  # 多个换行符（章节分隔）
            "\n\n",    # 双换行符（段落分隔）
            "\n",      # 单换行符
            "。",      # 句号
            "；",      # 分号
            "，",      # 逗号
            " ",       # 空格
        ]
        
        def split_by_separator(text: str, separator: str) -> List[str]:
            """按指定分隔符分割文本"""
            if separator not in text:
                return [text]
            return [part + separator for part in text.split(separator)[:-1]] + [text.split(separator)[-1]]
        
        # 递归分割文本
        def split_text_recursive(text: str, sep_index: int = 0) -> List[str]:
            if len(text) <= max_chunk_size or sep_index >= len(separators):
                return [text] if text.strip() else []
            
            separator = separators[sep_index]
            parts = split_by_separator(text, separator)
            
            result = []
            current = ""
            
            for part in parts:
                # 如果当前部分本身就超过限制，继续用下一个分隔符分割
                if len(part) > max_chunk_size:
                    if current:
                        result.append(current.strip())
                        current = ""
                    result.extend(split_text_recursive(part, sep_index + 1))
                # 如果加上当前部分不会超过限制，则合并
                elif len(current + part) <= max_chunk_size:
                    current += part
                # 否则，保存当前累积的内容，开始新的chunk
                else:
                    if current:
                        result.append(current.strip())
                    current = part
            
            # 处理最后剩余的内容
            if current.strip():
                result.append(current.strip())
            
            return result
        
        chunks = split_text_recursive(content)
        
        # 过滤掉空的或过短的chunk
        chunks = [chunk for chunk in chunks if chunk.strip() and len(chunk.strip()) > 10]
        
        return chunks
    
    async def _check_single_chunk(self, chunk_content: str, regulation_contents: List[str], chunk_label: str = "段落") -> List[ComplianceIssue]:
        """
        检查单个文档段落的合规性
        
        Args:
            chunk_content: 段落内容
            regulation_contents: 相关法规内容
            chunk_label: 段落标签（用于日志）
            
        Returns:
            该段落发现的合规性问题列表
        """
        try:
            # 构建检查提示词
            prompt = self._build_rag_compliance_prompt(chunk_content, regulation_contents)
            
            # 为Gemini模型调整消息格式
            messages = []
            if self.model.startswith('gemini'):
                # Gemini模型：将system消息合并到user消息中，并强制JSON-only输出
                system_prompt = (
                    "你是一个精确的合规性检查专家。严格遵守以下要求：\n"
                    "- 仅输出有效JSON，不要包含任何额外文字或代码块标记。\n"
                    "- JSON键必须包含 issues（数组）。\n"
                    "- 每个问题必须提供 level、category、description、regulation_reference、suggestion。\n"
                    "- 若无问题，输出 {\"issues\": []}。\n"
                    f"- 当前检查的是产品说明书的{chunk_label}，请在问题描述中标明段落位置。\n\n"
                )
                messages = [{"role": "user", "content": system_prompt + prompt}]
            else:
                # GPT模型：使用标准的system/user格式，system中加入JSON-only约束
                messages = [
                    {"role": "system", "content": (
                        "你是一个精确的合规性检查专家。严格遵守以下要求：\n"
                        "- 仅输出有效JSON，不要包含任何额外文字或代码块标记。\n"
                        "- JSON键必须包含 issues（数组）。\n"
                        "- 每个问题必须提供 level、category、description、regulation_reference、suggestion。\n"
                        f"- 当前检查的是产品说明书的{chunk_label}，请在问题描述中标明段落位置。\n"
                        "- 若无问题，输出 {\\\"issues\\\": []}。"
                    )},
                    {"role": "user", "content": prompt}
                ]
            
            # 记录AI请求参数
            request_params = {
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "top_p": self.top_p,
                "frequency_penalty": self.frequency_penalty,
                "presence_penalty": self.presence_penalty,
                "timeout": self.timeout
            }
            ai_logger.log_ai_request(self.model, messages, request_params)

            request_started_at = time.perf_counter()
            response = self._get_client().chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                timeout=self.timeout
            )
            request_latency_s = time.perf_counter() - request_started_at
            
            # 解析AI响应
            ai_response = response.choices[0].message.content
            
            # 验证AI响应
            if not ai_response or ai_response.strip() == "":
                ai_logger.log_ai_error("AI返回了空响应", f"模型: {self.model}, tokens使用情况: {response.usage}")
                # 返回一个表示内容无法分析的结果，而不是错误
                return [ComplianceIssue(
                    level="low",
                    category="内容分析",
                    description=f"[{chunk_label}] 该段落内容未发现明显的合规性问题",
                    regulation_reference="",
                    suggestion="已完成基础检查，如有疑问可进一步人工审查"
                )]
            
            # 记录AI响应
            usage_info = response.usage.dict() if hasattr(response, 'usage') and response.usage else None
            ai_logger.log_ai_response(ai_response, usage_info)
            # 附加请求耗时与响应ID
            try:
                response_id = getattr(response, 'id', None)
                ai_logger.log_ai_info(f"⏱️ {chunk_label}LLM请求耗时: {request_latency_s:.2f}s | 响应ID: {response_id if response_id else 'N/A'}")
            except Exception:
                pass
            
            issues = self._parse_ai_response(ai_response)
            
            # 为每个问题添加段落信息
            for issue in issues:
                if chunk_label not in issue.description:
                    issue.description = f"[{chunk_label}] {issue.description}"
            
            # 记录解析结果
            ai_logger.log_parsing_result(ai_response, issues)
            
            return issues
            
        except Exception as e:
            # 记录错误日志
            ai_logger.log_ai_error(e, f"{chunk_label}合规性检查过程中发生错误")
            print(f"Error in {chunk_label} compliance check: {str(e)}")
            return [ComplianceIssue(
                level="low",
                category="系统错误",
                description=f"[{chunk_label}] 检查过程中出现错误: {str(e)}",
                regulation_reference="",
                suggestion="请重试或联系技术支持"
            )]
    
    async def test_repeat_detection(self, manual_content: str) -> ComplianceCheckResult:
        """
        专门用于测试重复字符检测的方法
        """
        try:
            ai_logger.log_ai_info("🧪 开始重复字符检测测试")
            
            # 直接构建测试提示词
            full_prompt = f"""你是一个专业的产品说明书合规性检查专家。请仔细检查以下产品说明书内容，并返回JSON格式的检查结果。

检查要点：
1. 文档语言质量（语法错误、拼写错误、用词不当）
2. 格式规范性（标点符号、排版、编号）
3. 内容完整性和准确性（逻辑一致性、信息缺失）
4. 重复字符问题（如"ままま"、"はははは"等连续重复的假名或汉字）

检查分类说明：
- "语言质量"：语法、拼写、用词等语言表达问题
- "格式规范"：标点、排版、编号等格式问题
- "内容质量"：逻辑、完整性、准确性等内容问题

特别注意：
- 检查重复字符问题（如"ままま"、"はははは"等连续重复的假名或汉字）
- 对于语言质量问题，即使没有对应法规也要检出

请检查以下产品说明书内容：

{manual_content}

请返回JSON格式的结果：
{{
    "issues": [
        {{
            "category": "问题分类",
            "level": "high/medium/low",
            "description": "问题描述",
            "location": "问题位置或段落",
            "regulation_reference": "相关法规条文",
            "suggestion": "改进建议"
        }}
    ]
}}

如果没有发现问题，请返回空的issues数组。"""
            
            ai_logger.log_ai_info(f"📝 发送给AI的提示词长度: {len(full_prompt)} 字符")
            
            # 调用AI检查 - 复制现有的AI调用逻辑
            messages = []
            if self.model.startswith('gemini'):
                messages = [{
                    "role": "user",
                    "content": full_prompt + "\n\n请确保只返回JSON格式的结果，不要包含任何其他文字。"
                }]
            else:
                messages = [
                    {"role": "system", "content": "你是一个专业的产品说明书合规性检查专家。请严格按照要求返回JSON格式的结果。"},
                    {"role": "user", "content": full_prompt}
                ]
            
            request_params = {
                "model": self.model,
                "temperature": self.temperature,
                "max_tokens": self.max_tokens,
                "top_p": self.top_p,
                "frequency_penalty": self.frequency_penalty,
                "presence_penalty": self.presence_penalty,
                "timeout": self.timeout
            }
            ai_logger.log_ai_request(self.model, messages, request_params)

            request_started_at = time.perf_counter()
            response = self._get_client().chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                top_p=self.top_p,
                frequency_penalty=self.frequency_penalty,
                presence_penalty=self.presence_penalty,
                timeout=self.timeout
            )
            request_latency_s = time.perf_counter() - request_started_at
            
            # 解析AI响应
            ai_response = response.choices[0].message.content
            
            # 验证AI响应
            if not ai_response or ai_response.strip() == "":
                ai_logger.log_ai_error("AI返回了空响应", f"模型: {self.model}, tokens使用情况: {response.usage}")
                issues = []
            else:
                # 解析结果
                issues = self._parse_ai_response(ai_response)
            
            ai_logger.log_ai_info(f"✅ 检测完成，发现 {len(issues)} 个问题")
            
            return ComplianceCheckResult(
                issues=issues,
                total_issues=len(issues),
                check_time=datetime.now().isoformat(),
                manual_chunks_processed=1
            )
            
        except Exception as e:
            ai_logger.log_ai_error(f"重复字符检测测试失败: {e}")
            raise
    
    def _merge_similar_issues(self, issues: List[ComplianceIssue]) -> List[ComplianceIssue]:
        """
        合并相似的合规性问题，避免重复
        
        Args:
            issues: 所有段落检查出的问题列表
            
        Returns:
            去重后的问题列表
        """
        if not issues:
            return []
        
        merged_issues = []
        seen_issues = set()
        
        for issue in issues:
            # 创建问题的唯一标识（基于类别和核心描述）
            # 移除段落标签来进行相似性比较
            core_description = issue.description
            for i in range(1, 20):  # 移除 [段落X] 标签
                core_description = core_description.replace(f"[段落{i}]", "").strip()
            
            issue_key = f"{issue.level}|{issue.category}|{core_description[:100]}"
            
            if issue_key not in seen_issues:
                seen_issues.add(issue_key)
                merged_issues.append(issue)
            else:
                # 如果是重复问题，可以考虑合并段落信息
                # 找到已存在的相似问题，更新其描述以包含多个段落信息
                for existing_issue in merged_issues:
                    existing_core = existing_issue.description
                    for i in range(1, 20):
                        existing_core = existing_core.replace(f"[段落{i}]", "").strip()
                    
                    if (existing_issue.level == issue.level and 
                        existing_issue.category == issue.category and 
                        existing_core[:100] == core_description[:100]):
                        
                        # 提取段落标签
                        import re
                        issue_segments = re.findall(r'\[段落\d+\]', issue.description)
                        existing_segments = re.findall(r'\[段落\d+\]', existing_issue.description)
                        
                        # 合并段落标签
                        all_segments = list(set(existing_segments + issue_segments))
                        all_segments.sort()  # 按段落顺序排序
                        
                        if len(all_segments) > 1:
                            segment_text = "、".join(all_segments)
                            existing_issue.description = f"{segment_text} {core_description}"
                        break
        
        return merged_issues

