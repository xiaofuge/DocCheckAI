#!/usr/bin/env python3
"""
简单的API测试脚本
"""
import requests
import json
import os

API_BASE = "http://localhost:8000"

def test_health():
    """测试健康检查"""
    response = requests.get(f"{API_BASE}/health")
    print(f"健康检查: {response.status_code} - {response.json()}")

def test_upload_sample_documents():
    """上传示例文档"""
    # 上传法规文书
    regulation_file = "data/regulations/sample_regulation.txt"
    if os.path.exists(regulation_file):
        with open(regulation_file, 'rb') as f:
            files = {'file': ('sample_regulation.txt', f, 'text/plain')}
            data = {'document_type': 'regulation'}
            response = requests.post(f"{API_BASE}/api/upload", files=files, data=data)
            print(f"上传法规文书: {response.status_code} - {response.json()}")
    
    # 上传产品说明书
    manual_file = "data/samples/sample_manual.txt"
    if os.path.exists(manual_file):
        with open(manual_file, 'rb') as f:
            files = {'file': ('sample_manual.txt', f, 'text/plain')}
            data = {'document_type': 'manual'}
            response = requests.post(f"{API_BASE}/api/upload", files=files, data=data)
            print(f"上传产品说明书: {response.status_code} - {response.json()}")

def test_list_documents():
    """获取文档列表"""
    response = requests.get(f"{API_BASE}/api/documents")
    if response.status_code == 200:
        docs = response.json()
        print(f"文档列表 ({len(docs)} 个):")
        for doc in docs:
            print(f"  - {doc['filename']} ({doc['document_type']}) - {doc['status']}")
        return docs
    else:
        print(f"获取文档列表失败: {response.status_code}")
        return []

def test_compliance_check(docs):
    """测试合规检查"""
    manuals = [d for d in docs if d['document_type'] == 'manual' and d['status'] == 'processed']
    regulations = [d for d in docs if d['document_type'] == 'regulation' and d['status'] == 'processed']
    
    if manuals and regulations:
        manual_id = manuals[0]['id']
        regulation_ids = [regulations[0]['id']]
        
        payload = {
            'manual_id': manual_id,
            'regulation_ids': regulation_ids
        }
        
        print(f"执行合规检查: 说明书 {manuals[0]['filename']} vs 法规 {regulations[0]['filename']}")
        response = requests.post(f"{API_BASE}/api/check-compliance", json=payload)
        
        if response.status_code == 200:
            result = response.json()
            print(f"检查完成: {result['summary']}")
            print(f"发现 {len(result['issues'])} 个问题")
            for issue in result['issues']:
                print(f"  - [{issue['level']}] {issue['category']}: {issue['description']}")
        else:
            print(f"合规检查失败: {response.status_code} - {response.text}")
    else:
        print("没有足够的文档进行合规检查")

if __name__ == "__main__":
    print("=== QAAI API 测试 ===")
    
    try:
        # 测试健康检查
        test_health()
        
        # 上传示例文档
        print("\n=== 上传示例文档 ===")
        test_upload_sample_documents()
        
        # 获取文档列表
        print("\n=== 文档列表 ===")
        docs = test_list_documents()
        
        # 测试合规检查（需要OpenAI API Key）
        print("\n=== 合规检查 ===")
        test_compliance_check(docs)
        
        print("\n=== 测试完成 ===")
        print("如果要使用合规检查功能，请在 .env 文件中设置 OPENAI_API_KEY")
        
    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        print("请确保后端服务正在运行: python3 start_backend.py")


































