# QAAI 使用指南

## 系统概述

QAAI（Quality Assurance AI）是一个智能产品说明书法规合规检查系统，可以帮助QA部门自动检查产品说明书是否符合相关法规要求。

## 功能特点

✅ **已实现功能**：
- 文档上传（支持PDF、Word、TXT格式）
- 文档管理（查看、预览文档）
- 智能文本提取
- AI驱动的合规性检查
- 详细的检查报告生成
- 检查历史记录
- 现代化的Web用户界面

## 快速开始

### 1. 环境准备

确保已安装：
- Python 3.8+
- Node.js 16+
- 有效的OpenAI API Key

### 2. 安装依赖

```bash
# 安装Python依赖
pip install -r requirements.txt

# 安装前端依赖
cd frontend
npm install
cd ..
```

### 3. 配置环境

```bash
# 复制环境配置文件
cp config.env .env

# 编辑 .env 文件，设置你的 OpenAI API Key
# OPENAI_API_KEY=your_openai_api_key_here
```

### 4. 启动服务

**启动后端**（终端1）：
```bash
python3 start_backend.py
```
后端服务将在 http://localhost:8000 启动

**启动前端**（终端2）：
```bash
./start_frontend.sh
```
前端服务将在 http://localhost:3000 启动

## 使用步骤

### 步骤1：上传法规文书
1. 打开浏览器访问 http://localhost:3000
2. 点击"文档上传"
3. 选择"法规文书"类型
4. 上传相关的法规文档（PDF、Word或TXT格式）

### 步骤2：上传产品说明书
1. 在"文档上传"页面
2. 选择"产品说明书"类型
3. 上传需要检查的产品说明书

### 步骤3：执行合规检查
1. 点击"合规检查"菜单
2. 在"选择产品说明书"下拉框中选择要检查的说明书
3. 在"选择法规文书"下拉框中选择相关的法规（可多选）
4. 点击"开始检查"按钮

### 步骤4：查看检查结果
系统将显示：
- 检查摘要
- 发现的问题列表
- 风险等级（高/中/低）
- 具体的改进建议
- 相关法规条文引用

### 步骤5：查看历史记录
在"检查历史"页面可以：
- 查看所有历史检查记录
- 点击"查看详情"重新查看检查结果
- 追踪问题解决进度

## 示例数据

系统提供了示例数据用于测试：

**法规文书示例**：`data/regulations/sample_regulation.txt`
- 电子电气产品中限用物质的限量要求
- 包含铅、汞、镉等有害物质的限制标准

**产品说明书示例**：`data/samples/sample_manual.txt`
- 智能手机产品说明书
- 包含产品规格、材料成分、安全信息等

## API接口

系统提供RESTful API，详细文档可访问：
http://localhost:8000/docs

主要接口：
- `POST /api/upload` - 上传文档
- `GET /api/documents` - 获取文档列表
- `POST /api/check-compliance` - 执行合规检查
- `GET /api/compliance-checks` - 获取检查历史

## 测试脚本

运行自动化测试：
```bash
python3 test_api.py
```

测试将验证：
- 系统健康状态
- 文档上传功能
- 文档列表获取
- 合规检查功能（需要OpenAI API Key）

## 注意事项

1. **OpenAI API Key**：合规检查功能需要有效的OpenAI API Key
2. **文档格式**：目前支持PDF、Word（.docx）、TXT格式
3. **文档大小**：建议单个文档不超过10MB
4. **网络连接**：合规检查需要稳定的网络连接调用OpenAI API

## 故障排除

### 后端无法启动
- 检查Python依赖是否完整安装
- 确认端口8000未被占用
- 查看终端错误信息

### 前端无法启动
- 检查Node.js版本（需要16+）
- 确认npm依赖已安装
- 确认端口3000未被占用

### 合规检查失败
- 检查.env文件中的OPENAI_API_KEY是否正确设置
- 确认网络连接正常
- 检查OpenAI API额度是否充足

### 文档上传失败
- 检查文档格式是否支持
- 确认文档未损坏
- 检查data/uploads目录权限

## 技术支持

如遇问题，请检查：
1. 系统日志输出
2. 浏览器开发者工具
3. API响应状态码和错误信息

---

**开发信息**：
- 后端：Python + FastAPI
- 前端：React + TypeScript + Ant Design
- AI引擎：OpenAI GPT-3.5-turbo
- 数据库：SQLite（开发环境）


































