#!/usr/bin/env python3
"""
法规检查测试脚本
"""

import os
import sys
import json
import asyncio
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.app.services.compliance_checker import ComplianceChecker
from backend.app.services.vector_service import get_vector_service
from backend.app.services.embedding_service import get_embedding_service
from backend.app.models.database import get_db
from backend.app.models.manual import Manual
from backend.app.models.regulation import Regulation

async def test_regulation_check():
    """测试法规检查功能"""
    print("🧪 QAAI 法规检查测试")
    print("=" * 80)
    
    # 测试内容（用户提供的日文描述）
    test_content = """本体にはリチウムコイン電池が内蔵されています。廃棄するときは、本体からリチウムコイン電池を取り外し（13ページ）、各自治体の指示に従って処分してください。"""
    
    print("📄 测试内容:")
    print(f"  语言: 日文")
    print(f"  内容: {test_content}")
    print(f"  长度: {len(test_content)} 字符")
    print()
    
    try:
        # 1. 初始化服务
        print("🔧 初始化服务...")
        embedding_service = get_embedding_service()
        vector_service = get_vector_service()
        compliance_checker = ComplianceChecker()
        
        print(f"  ✅ EmbeddingService: {embedding_service.model_name} ({embedding_service.vector_dimension}D)")
        print(f"  ✅ VectorService: {vector_service.qdrant_url}")
        print(f"  ✅ ComplianceChecker: 已初始化")
        print()
        
        # 2. 获取数据库中的法规数据
        print("🗄️ 获取数据库数据...")
        db = next(get_db())
        
        # 获取所有法规
        regulations = db.query(Regulation).limit(5).all()  # 限制为前5个法规
        if not regulations:
            print("  ❌ 数据库中没有法规数据")
            return False
        
        regulation_ids = [reg.id for reg in regulations]
        regulation_contents = [reg.content for reg in regulations if reg.content]
        
        print(f"  ✅ 找到 {len(regulations)} 个法规")
        print(f"  📋 法规ID: {regulation_ids[:3]}{'...' if len(regulation_ids) > 3 else ''}")
        
        # 创建临时的说明书记录（仅用于测试）
        test_manual_id = "test_manual_japanese"
        
        print()
        
        # 3. 执行法规检查
        print("🔍 执行法规检查...")
        print("-" * 50)
        
        result = await compliance_checker.check_compliance(
            manual_content=test_content,
            regulation_contents=regulation_contents,
            manual_id=test_manual_id,
            regulation_ids=regulation_ids
        )
        
        print("📊 检查结果:")
        print(f"  合规状态: {'✅ 合规' if result.is_compliant else '❌ 不合规'}")
        print(f"  风险等级: {result.risk_level}")
        print(f"  总体评分: {result.overall_score:.2f}")
        print()
        
        # 4. 显示详细结果
        print("📋 详细分析:")
        
        if result.issues:
            print(f"  🚨 发现 {len(result.issues)} 个潜在问题:")
            for i, issue in enumerate(result.issues, 1):
                print(f"    {i}. {issue.level.upper()}: {issue.description}")
                if issue.recommendation:
                    print(f"       💡 建议: {issue.recommendation}")
                print()
        else:
            print("  ✅ 未发现违规问题")
        
        if result.suggestions:
            print(f"  💡 改进建议 ({len(result.suggestions)} 条):")
            for i, suggestion in enumerate(result.suggestions, 1):
                print(f"    {i}. {suggestion}")
        else:
            print("  ℹ️ 暂无改进建议")
        
        print()
        
        # 5. 保存结果
        output_file = project_root / "test_result.json"
        result_dict = {
            "is_compliant": result.is_compliant,
            "risk_level": result.risk_level,
            "overall_score": result.overall_score,
            "issues": [{"level": issue.level, "description": issue.description, "recommendation": issue.recommendation} for issue in result.issues],
            "suggestions": result.suggestions,
            "check_time": result.check_time.isoformat() if result.check_time else None
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, ensure_ascii=False, indent=2)
        
        print(f"💾 结果已保存到: {output_file}")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def analyze_test_content():
    """分析测试内容的特点"""
    print("\n🔍 内容分析")
    print("=" * 80)
    
    test_content = """本体にはリチウムコイン電池が内蔵されています。廃棄するときは、本体からリチウムコイン電池を取り外し（13ページ）、各自治体の指示に従って処分してください。"""
    
    print("📝 内容特征:")
    print("  - 涉及锂电池相关内容")
    print("  - 包含废弃处理说明")
    print("  - 提及地方自治体指示")
    print("  - 包含页面引用（13页）")
    print("  - 语言：日文")
    print()
    
    print("🎯 预期检查重点:")
    print("  - 电池安全相关法规")
    print("  - 废弃物处理规定")
    print("  - 环保合规要求")
    print("  - 用户说明书规范")

if __name__ == "__main__":
    # 分析内容特征
    analyze_test_content()
    
    # 执行法规检查测试
    success = asyncio.run(test_regulation_check())
    
    if success:
        print("\n🎉 测试完成！法规检查功能运行正常。")
    else:
        print("\n❌ 测试失败！请检查系统配置。")
        sys.exit(1)
