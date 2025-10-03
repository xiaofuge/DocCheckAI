#!/usr/bin/env python3
"""
配置验证脚本 - 确保embedding模型配置一致性
"""

import os
import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.app.config import Config
from backend.app.services.embedding_service import get_embedding_service
from backend.app.services.vector_service import get_vector_service

def verify_embedding_configuration():
    """验证embedding配置的一致性"""
    print("🔍 验证Embedding配置一致性...")
    print("=" * 80)
    
    # 1. 检查配置文件
    print("📋 配置文件信息:")
    print(f"  EMBEDDING_MODEL: {Config.EMBEDDING_MODEL}")
    print(f"  EMBEDDING_DIM: {Config.EMBEDDING_DIM}")
    print(f"  VECTOR_DIMENSION: {Config.VECTOR_DIMENSION}")
    print(f"  EMBEDDING_BINDING: {Config.EMBEDDING_BINDING}")
    print(f"  EMBEDDING_BINDING_HOST: {Config.EMBEDDING_BINDING_HOST}")
    print()
    
    # 2. 检查embedding服务
    try:
        embedding_service = get_embedding_service()
        print("🧠 EmbeddingService 信息:")
        print(f"  模型名称: {embedding_service.model_name}")
        print(f"  向量维度: {embedding_service.vector_dimension}")
        print(f"  提供商: {embedding_service.provider}")
        print(f"  API Base URL: {embedding_service.client.base_url}")
        print()
    except Exception as e:
        print(f"❌ EmbeddingService 初始化失败: {e}")
        return False
    
    # 3. 检查向量服务
    try:
        vector_service = get_vector_service()
        print("🗄️ VectorService 信息:")
        print(f"  向量维度: {vector_service.vector_dimension}")
        print(f"  Qdrant URL: {vector_service.qdrant_url}")
        print(f"  法规集合: {vector_service.regulation_collection_name}")
        print(f"  说明书集合: {vector_service.manual_collection_name}")
        print(f"  Embedding模型: {vector_service.embedding_service.model_name}")
        print()
    except Exception as e:
        print(f"❌ VectorService 初始化失败: {e}")
        return False
    
    # 4. 验证一致性
    print("✅ 一致性检查:")
    
    # 检查模型名称
    config_model = Config.EMBEDDING_MODEL
    service_model = embedding_service.model_name
    vector_service_model = vector_service.embedding_service.model_name
    
    if config_model == service_model == vector_service_model:
        print(f"  ✅ 模型名称一致: {config_model}")
    else:
        print(f"  ❌ 模型名称不一致:")
        print(f"     配置: {config_model}")
        print(f"     EmbeddingService: {service_model}")
        print(f"     VectorService: {vector_service_model}")
        return False
    
    # 检查向量维度
    config_dim = Config.EMBEDDING_DIM
    vector_dim = Config.VECTOR_DIMENSION
    service_dim = embedding_service.vector_dimension
    vector_service_dim = vector_service.vector_dimension
    
    if config_dim == vector_dim == service_dim == vector_service_dim:
        print(f"  ✅ 向量维度一致: {config_dim}")
    else:
        print(f"  ❌ 向量维度不一致:")
        print(f"     EMBEDDING_DIM: {config_dim}")
        print(f"     VECTOR_DIMENSION: {vector_dim}")
        print(f"     EmbeddingService: {service_dim}")
        print(f"     VectorService: {vector_service_dim}")
        return False
    
    print()
    print("🎉 所有配置验证通过！系统使用统一的embedding模型配置。")
    return True

def test_embedding_generation():
    """测试embedding生成功能"""
    print("\n🧪 测试Embedding生成...")
    print("=" * 80)
    
    try:
        embedding_service = get_embedding_service()
        
        # 测试文本
        test_text = "这是一个测试文本，用于验证embedding生成功能。"
        print(f"测试文本: {test_text}")
        
        # 生成embedding
        embedding = embedding_service.get_embedding(test_text)
        
        print(f"✅ Embedding生成成功!")
        print(f"  向量维度: {len(embedding)}")
        print(f"  向量预览: {embedding[:5]}...")
        print(f"  模型: {embedding_service.model_name}")
        
        return True
        
    except Exception as e:
        print(f"❌ Embedding生成失败: {e}")
        return False

if __name__ == "__main__":
    print("🚀 QAAI 系统配置验证")
    print("=" * 80)
    
    # 验证配置
    config_ok = verify_embedding_configuration()
    
    # 测试功能
    if config_ok:
        test_ok = test_embedding_generation()
        
        if test_ok:
            print("\n🎯 验证总结: 所有检查通过，系统配置正确！")
            sys.exit(0)
    
    print("\n❌ 验证总结: 发现配置问题，请检查配置文件。")
    sys.exit(1)











