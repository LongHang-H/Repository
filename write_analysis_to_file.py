import asyncio
import os
from financial_analysis_langgraph import FinancialAnalysisRunner

async def main():
    # 创建分析运行器
    runner = FinancialAnalysisRunner()

    # 定义测试参数
    company_name = "安徽省征信股份有限公司"
    financial_documents = [
        "C:/Users/dell/Downloads/2023财报.pdf"
    ]

    print(f"开始对 {company_name} 进行财务分析...")
    print(f"使用的财务报表: {financial_documents}")

    # 执行分析
    result = await runner.analyze(
        company_name=company_name,
        financial_documents=financial_documents,
        user_prompt="请基于提供的财务报表进行全面的财务分析，重点关注资产负债结构、盈利能力和现金流状况，所有数值精确到小数点后两位。"
    )

    # 获取财务分析结果
    financial_analysis = result.get("financial_analysis", "未生成分析报告")

    # 写入指定文件
    output_path = r"C:\Users\dell\Desktop\graduation design\text.txt"

    # 确保目录存在
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(financial_analysis)

    print(f"财务分析已成功写入文件: {output_path}")

    # 同时打印结果
    print("\n" + "="*50)
    print("财务分析结果:")
    print("="*50)
    print(financial_analysis)

    print("\n" + "="*50)
    print("执行状态信息:")
    print("="*50)
    print(f"最后执行步骤: {result.get('current_step', 'unknown')}")

    if result.get("error_message"):
        print(f"错误信息: {result.get('error_message')}")

    print(f"\nOCR解析结果数量: {len(result.get('ocr_results', []))}")
    try:
        print(f"解析的财务数据: {result.get('parsed_financial_data', '无')}")
    except UnicodeEncodeError:
        print("解析的财务数据: [无法显示，存在编码问题]")

if __name__ == "__main__":
    asyncio.run(main())