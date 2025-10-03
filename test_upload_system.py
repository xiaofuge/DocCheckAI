#!/usr/bin/env python3
"""
测试文档上传系统的脚本
"""
import os
import sys
import requests
import json
from pathlib import Path

# 添加后端目录到Python路径
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

def test_api_connection():
    """测试API连接"""
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ 后端API连接正常")
            return True
        else:
            print(f"❌ 后端API响应异常: {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ 无法连接到后端API: {e}")
        return False

def test_regulations_api():
    """测试法规API"""
    try:
        response = requests.get("http://localhost:8000/api/regulations", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 法规API正常，当前法规数量: {len(data.get('regulations', []))}")
            return True
        else:
            print(f"❌ 法规API响应异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 法规API测试失败: {e}")
        return False

def test_manuals_api():
    """测试产品说明书API"""
    try:
        response = requests.get("http://localhost:8000/api/manuals", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 产品说明书API正常，当前说明书数量: {len(data.get('data', []))}")
            return True
        else:
            print(f"❌ 产品说明书API响应异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 产品说明书API测试失败: {e}")
        return False

def test_vector_service():
    """测试向量数据库服务"""
    try:
        response = requests.get("http://localhost:8000/api/vector/processing-health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ 向量数据库服务正常")
            print(f"   - Qdrant连接状态: {'正常' if data.get('qdrant_healthy') else '异常'}")
            print(f"   - 嵌入服务状态: {'正常' if data.get('embedding_healthy') else '异常'}")
            return True
        else:
            print(f"❌ 向量数据库服务响应异常: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 向量数据库服务测试失败: {e}")
        return False

def test_file_upload_validation():
    """测试文件上传验证"""
    # 创建一个测试文本文件
    test_file_path = "/tmp/test_manual.txt"
    test_content = """
    产品说明书测试文档
    
    产品名称：测试产品
    制造商：测试公司
    型号：TEST-001
    
    产品描述：
    这是一个用于测试系统功能的产品说明书文档。
    包含产品的基本信息和使用说明。
    
    安全警告：
    请按照说明书正确使用产品。
    """
    
    try:
        # 创建测试文件
        with open(test_file_path, 'w', encoding='utf-8') as f:
            f.write(test_content)
        
        # 测试文件验证API
        with open(test_file_path, 'rb') as f:
            files = {'file': ('test_manual.txt', f, 'text/plain')}
            response = requests.post(
                "http://localhost:8000/api/manuals/validate",
                files=files,
                timeout=30
            )
        
        if response.status_code == 200:
            data = response.json()
            if data.get('valid'):
                print("✅ 文件上传验证功能正常")
                preview = data.get('processing_preview', {})
                print(f"   - 预估Token数: {preview.get('estimated_tokens', 'N/A')}")
                print(f"   - 预估分块数: {preview.get('estimated_chunks', 'N/A')}")
                return True
            else:
                print(f"❌ 文件验证失败: {data.get('error', '未知错误')}")
                return False
        else:
            print(f"❌ 文件验证API响应异常: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ 文件上传验证测试失败: {e}")
        return False
    finally:
        # 清理测试文件
        if os.path.exists(test_file_path):
            os.remove(test_file_path)

def main():
    """主测试函数"""
    print("=" * 60)
    print("🧪 QAAI 文档上传系统测试")
    print("=" * 60)
    
    tests = [
        ("API连接测试", test_api_connection),
        ("法规API测试", test_regulations_api),
        ("产品说明书API测试", test_manuals_api),
        ("向量数据库服务测试", test_vector_service),
        ("文件上传验证测试", test_file_upload_validation),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🔍 {test_name}...")
        try:
            if test_func():
                passed += 1
            else:
                print(f"   ❌ {test_name} 失败")
        except Exception as e:
            print(f"   ❌ {test_name} 异常: {e}")
    
    print("\n" + "=" * 60)
    print(f"📊 测试结果: {passed}/{total} 项测试通过")
    
    if passed == total:
        print("🎉 所有测试通过！系统功能正常")
        return True
    else:
        print("⚠️  部分测试失败，请检查系统配置")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)




























