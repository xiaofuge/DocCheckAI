# 智能产品说明书法规合规检查系统

## 项目概述

这是一个专为制造企业QA部门设计的AI产品，用于自动检查产品说明书是否符合国家法规要求，特别是关于有害物质和其他产品质量规定。

## 主要功能

### 1. 法规知识库管理
- 存储和更新相关法规条文
- 支持多种法规类型（有害物质、质量标准、安全规定等）
- 自动更新法规变更

### 2. 智能文档解析
- 自动提取说明书中的关键信息
- 识别产品规格、成分、用途等关键要素
- 支持多种文档格式（PDF、Word、Excel等）

### 3. 合规性检查引擎
- AI驱动的法规符合性分析
- 实时检查有害物质含量是否符合标准
- 验证产品标识和说明的完整性

### 4. 风险评估报告
- 生成详细的合规性报告
- 提供风险等级评估
- 给出改进建议

### 5. 用户管理界面
- 直观的Web操作界面
- 支持批量文档检查
- 历史记录和报告管理

## 技术架构

- **后端**: Python + FastAPI
- **AI引擎**: OpenAI GPT + 自定义NLP模型
- **数据库**: PostgreSQL + Redis
- **前端**: React + TypeScript
- **文档处理**: PyPDF2, python-docx, pandas

## 快速开始

### 环境要求
- Python 3.8+
- Node.js 16+
- OpenAI API Key

### 安装步骤

1. **克隆项目**
```bash
git clone <repository-url>
cd QAAI
```

2. **配置环境变量**
```bash
cp config.env .env
# 编辑 .env 文件，设置你的 OpenAI API Key
```

3. **安装后端依赖**
```bash
pip install -r requirements.txt
```

4. **安装前端依赖**
```bash
cd frontend
npm install
cd ..
```

### 启动服务

#### 方式一：一键启动（推荐）
```bash
python main.py
```
这将同时启动前端和后端服务，并提供完整的系统检查。

#### 方式二：快速启动
```bash
python start.py
```
快速启动前端和后端服务。

#### 方式三：分别启动
1. **启动后端服务**
```bash
python start_backend.py
```
后端服务将在 http://localhost:8000 启动

2. **启动前端服务**（新终端窗口）
```bash
./start_frontend.sh
```
前端服务将在 http://localhost:3000 启动

### 系统安装

如果是首次使用，建议先运行安装脚本：
```bash
python setup.py
```
这将自动检查系统要求、安装依赖、创建必要目录并初始化数据库。

### 使用说明

#### 🔧 系统功能概览
1. **法规文档管理** - 上传和管理法规标准文档
2. **产品说明书上传** - 上传待检查的产品说明书
3. **合规检查** - 执行AI驱动的合规性分析
4. **文档管理** - 查看和管理所有上传的文档
5. **检查历史** - 查看历史检查记录和报告

#### 📋 操作流程
1. **上传法规文档**：
   - 访问"法规文档管理"页面
   - 选择已有法规或创建新法规分类
   - 上传PDF格式的法规文档
   - 系统自动进行文本提取和向量化处理

2. **上传产品说明书**：
   - 访问"产品说明书上传"页面
   - 填写产品基本信息（名称、类型、制造商等）
   - 上传产品说明书文档（支持PDF、Word、TXT格式）
   - 系统自动验证和处理文档

3. **执行合规检查**：
   - 访问"合规检查"页面
   - 选择要检查的产品说明书
   - 选择适用的法规标准
   - 点击"开始合规检查"
   - 查看详细的检查结果和建议

4. **查看结果和历史**：
   - 在"检查历史"页面查看所有检查记录
   - 导出检查报告（PDF/Excel格式）
   - 查看问题详情和改进建议

### 示例数据

项目提供了示例数据文件：
- `data/regulations/sample_regulation.txt` - 示例法规文书
- `data/samples/sample_manual.txt` - 示例产品说明书

可以使用这些文件进行功能测试。

### 测试系统

运行测试脚本验证系统功能：
```bash
python test_upload_system.py
```

### API文档

后端服务启动后，可以访问 http://localhost:8000/docs 查看自动生成的API文档。

### 常用命令

```bash
# 完整安装和启动
python setup.py && python main.py

# 仅检查环境配置
python main.py --check-env

# 仅启动后端
python main.py --backend-only

# 仅启动前端
python main.py --frontend-only

# 安装依赖后启动
python main.py --install
```

## 许可证

MIT License



