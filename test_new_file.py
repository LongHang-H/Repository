import asyncio
from financial_analysis_langgraph import FinancialAnalysisRunner

async def main():
    runner = FinancialAnalysisRunner()

    result = await runner.analyze(
        company_name="安徽省征信股份有限公司",
        financial_documents=[
            "C:/Users/dell/Downloads/2023财报.pdf"
        ],
        user_prompt="请基于提供的财务报表进行全面的财务分析，重点关注资产负债结构、盈利能力和现金流状况，所有数值精确到小数点后两位。"
    )

    print("\n=== 最终财务分析报告 ===")
    print(result.get("financial_analysis", "未生成分析报告"))

    print("\n=== 执行步骤 ===")
    print(f"最后执行步骤: {result.get('current_step', 'unknown')}")

    if result.get("error_message"):
        print(f"\n错误信息: {result.get('error_message')}")

    print(f"\n解析的财务数据: {result.get('parsed_financial_data', '无')}")


if __name__ == "__main__":
    asyncio.run(main())