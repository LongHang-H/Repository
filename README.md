# 财务报表分析LangGraph实现

这是一个将原有的Dify DSL工作流转换为LangGraph架构的实现，专门用于财务报表分析。

## 功能说明

此系统能够：
1. 接收企业名称和财务报表文件
2. 使用OCR技术解析文档内容
3. 提取关键财务数据（资产负债表、利润表、现金流量表等）
4. 生成专业的财务分析报告
5. 集成外部API查询功能

## 架构变更

### 原始DSL架构
- 使用Dify的可视化工作流引擎
- 依赖mineru插件进行OCR解析
- 使用Tongyi-Qwen-Online模型
- 集成Dify内部工具API

### 新LangGraph架构
- 使用Python实现的工作流图
- 集成OCR功能（可配置不同引擎）
- 集成通义千问qwen-max模型
- 集成外部API接口

## 安装依赖

```bash
pip install langgraph langchain-openai langchain-community python-multipart
```

## 配置说明

编辑`config.json`文件以配置系统参数：

- `model_config`: 配置语言模型参数，已预设通义千问API密钥
- `ocr_config`: 配置OCR引擎参数
- `dify_api_config`: 配置外部API接口参数
- `financial_analysis_config`: 配置财务分析相关参数

## 环境变量设置

根据所使用的模型提供商设置相应的API密钥：

```bash
# 如果使用通义千问（推荐）
export QWEN_API_KEY='sk-f6c4d15a94ce4c49abfe70cdc9d928e9'

# 如果使用OpenAI
export OPENAI_API_KEY='your-openai-api-key'

# 如果使用Anthropic
export ANTHROPIC_API_KEY='your-anthropic-api-key'
```

注意：系统默认使用config.json中预设的通义千问API密钥，但如果设置了环境变量QWEN_API_KEY，则会优先使用环境变量中的密钥。

## 使用方法

### 基本用法

```python
import asyncio
from financial_analysis_langgraph import FinancialAnalysisRunner

async def main():
    runner = FinancialAnalysisRunner()

    result = await runner.analyze(
        company_name="示例公司",
        financial_documents=["财务报表.pdf"],
        user_prompt="重点关注资产负债结构"
    )

    print(result["financial_analysis"])

if __name__ == "__main__":
    asyncio.run(main())
```

### 作为独立脚本运行

```bash
python financial_analysis_langgraph.py
```

## 工作流程

1. **输入验证**：验证企业名称和财务文档
2. **文档解析**：使用OCR技术解析上传的文档
3. **数据提取**：从解析结果中提取关键财务指标
4. **API集成**：（可选）调用外部财务数据API
5. **财务分析**：生成详细的财务分析报告

## 主要改进

1. **更好的可扩展性**：易于添加新的节点和功能
2. **更强的可控性**：完全通过代码控制流程逻辑
3. **更灵活的集成**：支持多种模型提供商和OCR引擎
4. **更清晰的状态管理**：TypedDict定义明确的状态结构

## 与原始DSL的对比

| 特性 | 原始DSL | LangGraph实现 |
|------|---------|---------------|
| 开发语言 | 可视化拖拽 | Python代码 |
| 状态管理 | 内置 | TypedDict定义 |
| 模型提供商 | Tongyi-Online | 通义千问qwen-max（默认） |
| OCR引擎 | Mineru插件 | 可配置 |
| 扩展性 | 有限 | 高度可扩展 |

## 部署说明

1. 安装所有依赖包
2. 配置环境变量和config.json
3. 确保OCR引擎和模型API可访问
4. 运行应用程序

## 故障排除

如果遇到问题，请检查：
1. API密钥是否正确设置
2. 配置文件是否正确
3. 网络连接是否正常
4. 文件路径是否存在

## 许可证

MIT License