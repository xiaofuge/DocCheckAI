#!/usr/bin/env python3
"""
简单测试OpenAI客户端初始化
"""

import sys
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv("config.env")

try:
    from openai import OpenAI
    
    print("=== 测试OpenAI客户端初始化 ===")
    print(f"OpenAI API Key: {'已设置' if os.getenv('OPENAI_API_KEY') else '未设置'}")
    print(f"Base URL: {os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')}")
    
    # 最简单的初始化
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        timeout=60.0
    )
    
    print("✅ OpenAI客户端初始化成功！")
    
    # 尝试一个简单的调用
    print("\n=== 测试简单的LLM调用 ===")
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
        messages=[
            {"role": "user", "content": "你好，请回复'测试成功'"}
        ],
        max_tokens=50,
        temperature=0.1
    )
    
    result = response.choices[0].message.content
    print(f"LLM响应: {result}")
    print("✅ LLM调用成功！")
    
except Exception as e:
    print(f"❌ 错误: {str(e)}")
    import traceback
    traceback.print_exc()
