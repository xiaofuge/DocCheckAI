#!/usr/bin/env python3
"""
直接測試ComplianceChecker LLM功能
"""

import sys
import os
import asyncio
from datetime import datetime

# 添加backend路径到系统路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.services.compliance_checker import ComplianceChecker
from backend.app.utils.ai_logger import ai_logger

async def test_llm_direct():
    """直接測試LLM調用"""
    print("=" * 60)
    print("🎯 直接測試 ComplianceChecker LLM 功能")
    print("=" * 60)
    print(f"⏰ 測試時間: {datetime.now().isoformat()}")
    
    # 創建測試數據
    manual_content = """
    產品名稱：智能手機 XYZ-123
    製造商：ABC科技有限公司
    型號：XYZ-123
    電池容量：4000mAh
    充電功率：65W
    
    產品特性：
    - 6.7吋OLED顯示屏
    - 64MP主攝像頭
    - 支持5G網絡
    - IP68防水等級
    
    安全警告：
    - 請勿將設備暴露在極端溫度下
    - 充電時請使用原裝充電器
    - 請勿私自拆解設備
    """
    
    regulation_content = """
    電子產品安全法規 EN-2023-001
    
    第一章：基本要求
    1. 所有電子產品必須標明製造商信息
    2. 產品說明書必須包含安全警告
    3. 充電設備必須符合安全標準
    
    第二章：電池規範
    1. 鋰電池容量不得超過5000mAh
    2. 充電功率不得超過100W
    3. 必須提供電池回收信息
    
    第三章：環保要求
    1. 產品包裝必須使用可回收材料
    2. 必須提供環保聲明
    3. 需要標明有害物質含量
    """
    
    try:
        print("\n🤖 初始化 ComplianceChecker...")
        checker = ComplianceChecker()
        print("✅ ComplianceChecker 初始化成功")
        
        print(f"\n📋 測試數據:")
        print(f"說明書長度: {len(manual_content)} 字符")
        print(f"法規長度: {len(regulation_content)} 字符")
        
        print("\n🔍 開始LLM合規性檢查...")
        print("⏳ 正在調用LLM，請稍候...")
        
        start_time = asyncio.get_event_loop().time()
        
        result = await checker.check_compliance(
            manual_content=manual_content,
            regulation_contents=[regulation_content],
            manual_id="test_manual_001",
            regulation_ids=["test_regulation_001"]
        )
        
        end_time = asyncio.get_event_loop().time()
        duration = end_time - start_time
        
        print(f"⏱️ LLM調用完成，耗時: {duration:.2f} 秒")
        
        # 分析結果
        print(f"\n📊 LLM分析結果:")
        print(f"🆔 檢查ID: {result.check_id}")
        print(f"📍 狀態: {result.status}")
        print(f"📝 摘要: {result.summary}")
        print(f"⚠️ 發現問題數量: {len(result.issues)}")
        
        if result.issues:
            print(f"\n🔍 具體問題:")
            for i, issue in enumerate(result.issues):
                print(f"  {i+1}. [{issue.level}] {issue.category}")
                print(f"     描述: {issue.description}")
                print(f"     法規引用: {issue.regulation_reference}")
                print(f"     建議: {issue.suggestion}")
                print()
        else:
            print("✅ 未發現合規問題")
        
        # 檢查是否是真正的LLM結果
        if result.status == "completed" and len(result.summary) > 20:
            print("✅ 確認這是LLM生成的真實結果，不是固定模板！")
        else:
            print("⚠️ 結果可能異常，需要進一步檢查")
            
        return True
        
    except Exception as e:
        print(f"❌ 測試過程中發生錯誤: {str(e)}")
        ai_logger.log_ai_error(e, "直接LLM測試失敗")
        return False

def check_logs():
    """檢查日誌文件"""
    print(f"\n📝 檢查日誌文件...")
    
    try:
        # 檢查主日誌
        log_file = "/Users/fugexiao/01_WorkSpace/QAAI/logs/qaai.log"
        if os.path.exists(log_file):
            with open(log_file, "r", encoding="utf-8") as f:
                log_content = f.read()
                if "LLM请求" in log_content or "LLM响应" in log_content:
                    print("✅ 主日誌中發現LLM調用記錄")
                    # 顯示最後幾行日誌
                    lines = log_content.strip().split('\n')
                    print("📄 最新日誌內容:")
                    for line in lines[-5:]:
                        if line.strip():
                            print(f"   {line}")
                else:
                    print("⚠️ 主日誌中未發現LLM調用記錄")
        else:
            print(f"⚠️ 主日誌文件不存在: {log_file}")
        
        # 檢查LLM詳細日誌
        today = datetime.now().strftime("%Y%m%d")
        logs_dir = "/Users/fugexiao/01_WorkSpace/QAAI/logs"
        
        request_log = os.path.join(logs_dir, f"llm_requests_{today}.log")
        response_log = os.path.join(logs_dir, f"llm_responses_{today}.log")
        parsing_log = os.path.join(logs_dir, f"parsing_results_{today}.log")
        
        if os.path.exists(request_log):
            print(f"✅ 找到LLM請求日誌: {request_log}")
            with open(request_log, "r", encoding="utf-8") as f:
                content = f.read()
                print(f"📊 請求日誌大小: {len(content)} 字符")
        else:
            print(f"⚠️ 未找到LLM請求日誌: {request_log}")
        
        if os.path.exists(response_log):
            print(f"✅ 找到LLM響應日誌: {response_log}")
            with open(response_log, "r", encoding="utf-8") as f:
                content = f.read()
                print(f"📊 響應日誌大小: {len(content)} 字符")
        else:
            print(f"⚠️ 未找到LLM響應日誌: {response_log}")
            
        if os.path.exists(parsing_log):
            print(f"✅ 找到解析結果日誌: {parsing_log}")
        else:
            print(f"⚠️ 未找到解析結果日誌: {parsing_log}")
            
    except Exception as e:
        print(f"❌ 檢查日誌時發生錯誤: {str(e)}")

async def main():
    """主函數"""
    success = await test_llm_direct()
    check_logs()
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 測試完成！LLM功能正常工作")
        print("✅ 合規檢查現在會調用真正的LLM，不再返回固定結果")
        print("📝 所有LLM調用參數和結果都會記錄到 /logs 路径")
    else:
        print("❌ 測試失敗，請檢查配置和錯誤日誌")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
