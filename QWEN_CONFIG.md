# 通义千问配置说明

要使用通义千问作为LLM模型，请按照以下步骤进行配置：

## 1. 安装必要的依赖

```bash
pip install -r requirements.txt
# 如果使用通义千问，还需要安装：
pip install langchain-community
```

## 2. 配置API密钥

设置环境变量来配置通义千问API密钥：

```bash
# Windows
set QWEN_API_KEY=your-qwen-api-key

# Linux/Mac
export QWEN_API_KEY=your-qwen-api-key
```

或者，在Python代码中直接设置：

```python
import os
os.environ["QWEN_API_KEY"] = "your-qwen-api-key"
```

## 3. 使用通义千问模型

代码已经配置为优先使用通义千问qwen-max模型。当检测到QWEN_API_KEY环境变量时，系统将自动使用qwen-max模型。

## 4. 运行系统

```python
import asyncio
from financial_analysis_langgraph import FinancialAnalysisRunner

async def main():
    runner = FinancialAnalysisRunner()

    result = await runner.analyze(
        company_name="测试公司",
        financial_documents=["财务报表.pdf"],
        user_prompt="关注资产结构"
    )

    print(result["financial_analysis"])

asyncio.run(main())
```

## 5. 验证配置

运行测试脚本验证配置是否正确：

```bash
python test_financial_analysis.py
```

系统将自动检测可用的模型配置并优先使用通义千问qwen-max。