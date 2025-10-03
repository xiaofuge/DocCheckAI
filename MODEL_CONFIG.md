# QAAI 模型配置说明

## 大模型配置

QAAI 系统使用 **OpenAI GPT-3.5-turbo** 作为核心AI引擎，用于产品说明书的合规性检查。

## 环境变量配置

在 `.env` 文件中配置以下参数：

### 基础配置

```bash
# OpenAI API密钥 (必需)
OPENAI_API_KEY=your_openai_api_key_here

# OpenAI API 基础URL (可选)
OPENAI_BASE_URL=https://api.openai.com/v1
```

### 模型参数配置

| 参数 | 默认值 | 范围 | 说明 |
|------|--------|------|------|
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | - | OpenAI API 基础URL |
| `OPENAI_MODEL` | `gpt-3.5-turbo` | - | 使用的模型名称 |
| `OPENAI_TEMPERATURE` | `0.1` | 0.0-2.0 | 控制输出随机性，越低越确定 |
| `OPENAI_MAX_TOKENS` | `2000` | 1-4096 | 最大输出token数量 |
| `OPENAI_TOP_P` | `1.0` | 0.0-1.0 | 核采样参数 |
| `OPENAI_FREQUENCY_PENALTY` | `0.0` | -2.0-2.0 | 频率惩罚，降低重复内容 |
| `OPENAI_PRESENCE_PENALTY` | `0.0` | -2.0-2.0 | 存在惩罚，鼓励新话题 |
| `OPENAI_TIMEOUT` | `30` | 1-300 | API请求超时时间(秒) |

## 参数说明

### Base URL (基础URL)
- **默认值**: `https://api.openai.com/v1`
- **作用**: 指定 OpenAI API 的基础URL
- **使用场景**:
  - 使用 OpenAI 官方API: `https://api.openai.com/v1`
  - 使用代理服务: `https://your-proxy.com/v1`
  - 使用兼容的第三方服务: `https://api.third-party.com/v1`
  - 本地部署的模型服务: `http://localhost:8080/v1`

### Temperature (温度)
- **推荐值**: 0.1 (合规检查需要稳定输出)
- **作用**: 控制输出的随机性和创造性
- **低值**: 更确定、一致的输出
- **高值**: 更有创造性、多样化的输出

### Max Tokens (最大令牌数)
- **推荐值**: 2000
- **作用**: 限制AI响应的最大长度
- **考虑**: 合规检查报告需要详细，但不宜过长

### Top P (核采样)
- **推荐值**: 1.0
- **作用**: 控制词汇选择的多样性
- **说明**: 与temperature配合使用

### Frequency Penalty (频率惩罚)
- **推荐值**: 0.0
- **作用**: 减少重复短语的出现
- **合规检查**: 通常不需要惩罚，保持默认值

### Presence Penalty (存在惩罚)
- **推荐值**: 0.0
- **作用**: 鼓励引入新的话题和概念
- **合规检查**: 通常不需要惩罚，保持默认值

## 支持的模型

### OpenAI 模型
- `gpt-3.5-turbo` (推荐，成本效益高)
- `gpt-3.5-turbo-16k` (长文本支持)
- `gpt-4` (更高准确性，成本较高)
- `gpt-4-32k` (超长文本支持)

### 模型选择建议

| 场景 | 推荐模型 | 原因 |
|------|----------|------|
| 标准合规检查 | `gpt-3.5-turbo` | 性价比最优 |
| 复杂法规分析 | `gpt-4` | 更高准确性 |
| 长文档处理 | `gpt-3.5-turbo-16k` | 支持更长输入 |
| 批量处理 | `gpt-3.5-turbo` | 成本控制 |

## 性能优化

### 1. 成本优化
```bash
OPENAI_MODEL=gpt-3.5-turbo
OPENAI_MAX_TOKENS=1500
```

### 2. 准确性优化
```bash
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.05
OPENAI_MAX_TOKENS=2500
```

### 3. 速度优化
```bash
OPENAI_TIMEOUT=15
OPENAI_MAX_TOKENS=1000
```

## 常用配置示例

### 1. OpenAI 官方 API
```bash
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=sk-your-key-here
```

### 2. Azure OpenAI
```bash
OPENAI_BASE_URL=https://your-resource.openai.azure.com/openai/deployments/your-deployment
OPENAI_API_KEY=your-azure-key
```

### 3. 代理服务
```bash
OPENAI_BASE_URL=https://your-proxy-domain.com/v1
OPENAI_API_KEY=your-proxy-key
```

### 4. 本地模型服务 (如 Ollama)
```bash
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama  # 本地服务通常不需要真实密钥
OPENAI_MODEL=llama2    # 使用本地模型名称
```

## 使用注意事项

1. **API密钥安全**: 不要将API密钥提交到版本控制系统
2. **URL格式**: 确保base_url以正确的路径结尾 (通常是 `/v1`)
3. **网络访问**: 确保服务器能访问指定的base_url
4. **成本控制**: 监控API使用量，合理设置max_tokens
5. **网络稳定**: 确保网络连接稳定，适当设置timeout
6. **模型版本**: 定期检查OpenAI模型更新和废弃通知

## 故障排除

### 常见错误

1. **API密钥无效**
   ```
   Error: Invalid API key
   ```
   解决：检查.env文件中的OPENAI_API_KEY是否正确

2. **连接错误**
   ```
   Error: Connection error / Failed to connect
   ```
   解决：检查OPENAI_BASE_URL是否正确，确保网络可以访问该地址

3. **超时错误**
   ```
   Error: Request timeout
   ```
   解决：增加OPENAI_TIMEOUT值或检查网络连接

4. **URL格式错误**
   ```
   Error: Invalid URL / Bad request
   ```
   解决：确保OPENAI_BASE_URL格式正确，通常应以 `/v1` 结尾

5. **token限制**
   ```
   Error: Token limit exceeded
   ```
   解决：减少OPENAI_MAX_TOKENS或分段处理长文档

6. **模型不存在**
   ```
   Error: Model not found
   ```
   解决：检查OPENAI_MODEL参数是否为有效的模型名称，特别是使用第三方服务时

7. **SSL证书错误**
   ```
   Error: SSL certificate verify failed
   ```
   解决：检查HTTPS证书，或在开发环境中考虑使用HTTP

## 监控和日志

系统会自动记录：
- API调用次数
- 响应时间
- 错误信息
- Token使用量

建议定期检查日志以优化配置参数。
