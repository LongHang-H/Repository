import asyncio
import os
from financial_analysis_langgraph import FinancialAnalysisRunner

async def main():
    # 创建分析运行器
    runner = FinancialAnalysisRunner()

    # 定义测试参数
    company_name = "安徽省征信股份有限公司"
    financial_documents = [
        "2021 财务会计报表（合并）.pdf"
    ]

    print(f"开始对 {company_name} 进行财务分析...")
    print(f"使用的财务报表: {financial_documents}")

    # 执行分析
    result = await runner.analyze(
        company_name=company_name,
        financial_documents=financial_documents,
        user_prompt="请基于提供的财务报表进行全面的财务分析，重点关注资产负债结构、盈利能力和现金流状况，所有数值精确到小数点后两位。"
    )

    print("\\n" + "="*50)
    print("财务分析结果:")
    print("="*50)

    # 打印财务分析结果
    financial_analysis = result.get("financial_analysis", "未生成分析报告")
    print(financial_analysis)

    print("\\n" + "="*50)
    print("执行状态信息:")
    print("="*50)
    print(f"最后执行步骤: {result.get('current_step', 'unknown')}")

    if result.get("error_message"):
        print(f"错误信息: {result.get('error_message')}")

    print(f"\\nOCR解析结果数量: {len(result.get('ocr_results', []))}")
    print(f"解析的财务数据: {result.get('parsed_financial_data', '无')}")

if __name__ == "__main__":
    asyncio.run(main())