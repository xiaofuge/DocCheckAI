#!/usr/bin/env python3
"""
測試合規檢查LLM集成
"""

import requests
import json
import sys
import time
from datetime import datetime

# API配置
BASE_URL = "http://localhost:8000"

def test_compliance_api():
    """測試合規檢查API是否正常工作"""
    print("🧪 開始測試合規檢查LLM集成...")
    print(f"⏰ 測試時間: {datetime.now().isoformat()}")
    
    # 首先檢查後端是否正在運行
    try:
        health_response = requests.get(f"{BASE_URL}/docs", timeout=5)
        if health_response.status_code != 200:
            print("❌ 後端服務未正常運行，請先啟動後端服務")
            return False
    except requests.exceptions.RequestException:
        print("❌ 無法連接到後端服務，請確保後端正在運行")
        return False
    
    print("✅ 後端服務正在運行")
    
    # 獲取現有的說明書和法規
    try:
        print("\n📋 獲取現有說明書...")
        manuals_response = requests.get(f"{BASE_URL}/api/manuals/list")
        manuals = manuals_response.json()
        
        if not manuals or len(manuals) == 0:
            print("❌ 沒有找到說明書，請先上傳說明書文檔")
            return False
        
        print(f"✅ 找到 {len(manuals)} 個說明書")
        manual_id = manuals[0]["id"]
        print(f"📖 使用說明書: {manual_id}")
        
        print("\n📋 獲取現有法規...")
        regulations_response = requests.get(f"{BASE_URL}/api/regulations/list")
        regulations = regulations_response.json()
        
        if not regulations or len(regulations) == 0:
            print("❌ 沒有找到法規，請先上傳法規文檔")
            return False
        
        print(f"✅ 找到 {len(regulations)} 個法規")
        regulation_ids = [reg["id"] for reg in regulations[:2]]  # 使用前2個法規
        print(f"⚖️ 使用法規: {regulation_ids}")
        
    except Exception as e:
        print(f"❌ 獲取文檔列表失敗: {str(e)}")
        return False
    
    # 執行合規檢查
    try:
        print("\n🔍 執行合規檢查...")
        print("⏳ 正在調用LLM進行分析，請稍候...")
        
        request_data = {
            "manual_id": manual_id,
            "regulation_ids": regulation_ids
        }
        
        start_time = time.time()
        response = requests.post(
            f"{BASE_URL}/api/compliance/check",
            json=request_data,
            timeout=60  # LLM調用可能需要較長時間
        )
        end_time = time.time()
        
        print(f"⏱️ 請求耗時: {end_time - start_time:.2f} 秒")
        
        if response.status_code != 200:
            print(f"❌ 合規檢查失敗: {response.status_code}")
            print(f"錯誤信息: {response.text}")
            return False
        
        result = response.json()
        
        # 分析結果
        print("\n📊 合規檢查結果分析:")
        print(f"✅ 檢查狀態: {result['status']}")
        print(f"🆔 檢查ID: {result['check_id']}")
        
        issues = result['result']['issues']
        summary = result['result']['summary']
        
        print(f"📝 結果摘要: {summary}")
        print(f"⚠️ 發現問題數量: {len(issues)}")
        
        if len(issues) > 0:
            print("\n🔍 具體問題:")
            for i, issue in enumerate(issues):
                print(f"  {i+1}. [{issue['level']}] {issue['category']}")
                print(f"     描述: {issue['description']}")
                print(f"     建議: {issue['suggestion']}")
                print()
        else:
            print("✅ 未發現合規問題")
        
        # 驗證這確實是LLM的結果，而不是固定結果
        if summary != "恭喜！未發現合規性問題，产品说明书符合相关法规要求。":
            print("✅ 檢測到LLM生成的動態結果，不是固定模板")
        else:
            print("⚠️ 結果可能仍是模板，需要進一步驗證")
        
        return True
        
    except requests.exceptions.Timeout:
        print("❌ 請求超時，LLM調用可能需要更長時間")
        return False
    except Exception as e:
        print(f"❌ 合規檢查過程中發生錯誤: {str(e)}")
        return False

def check_logs():
    """檢查日誌文件"""
    print("\n📝 檢查日誌文件...")
    
    try:
        # 檢查主日誌
        with open("/Users/fugexiao/01_WorkSpace/QAAI/logs/qaai.log", "r", encoding="utf-8") as f:
            log_content = f.read()
            if "LLM请求" in log_content or "LLM响应" in log_content:
                print("✅ 主日誌中發現LLM調用記錄")
            else:
                print("⚠️ 主日誌中未發現LLM調用記錄")
        
        # 檢查LLM請求日誌
        import os
        today = datetime.now().strftime("%Y%m%d")
        request_log_path = f"/Users/fugexiao/01_WorkSpace/QAAI/logs/llm_requests_{today}.log"
        response_log_path = f"/Users/fugexiao/01_WorkSpace/QAAI/logs/llm_responses_{today}.log"
        
        if os.path.exists(request_log_path):
            print(f"✅ 找到LLM請求日誌: {request_log_path}")
        else:
            print(f"⚠️ 未找到LLM請求日誌: {request_log_path}")
        
        if os.path.exists(response_log_path):
            print(f"✅ 找到LLM響應日誌: {response_log_path}")
        else:
            print(f"⚠️ 未找到LLM響應日誌: {response_log_path}")
            
    except Exception as e:
        print(f"❌ 檢查日誌時發生錯誤: {str(e)}")

if __name__ == "__main__":
    print("=" * 60)
    print("🎯 QAAI 合規檢查 LLM 集成測試")
    print("=" * 60)
    
    success = test_compliance_api()
    check_logs()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 測試完成！LLM集成正常工作")
    else:
        print("❌ 測試失敗，請檢查配置和日誌")
    print("=" * 60)
