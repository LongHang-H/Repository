"""
使用示例 - 财务报表分析LangGraph系统
"""

import asyncio
from financial_analysis_langgraph import FinancialAnalysisRunner

async def example_usage():
    """
    使用示例
    """
    print("=== 财务报表分析系统使用示例 ===\n")

    # 创建分析器实例
    runner = FinancialAnalysisRunner()

    # 示例1: 分析公司财务状况（无文档）
    print("示例1: 基于已有信息分析公司财务状况")
    result1 = await runner.analyze(
        company_name="华泰股份有限公司",
        financial_documents=[],  # 无额外文档
        user_prompt="重点关注公司的资产负债结构和偿债能力"
    )

    print(f"分析完成，当前步骤: {result1.get('current_step')}")
    print(f"分析报告长度: {len(result1.get('financial_analysis', ''))} 字符")
    print("-" * 50)

    # 示例2: 处理财务文档
    print("\n示例2: 基于上传的财务文档进行分析")
    result2 = await runner.analyze(
        company_name="万华化学集团股份有限公司",
        financial_documents=[],  # 实际使用时添加真实文档路径
        user_prompt="重点分析盈利能力和现金流量状况"
    )

    print(f"分析完成，当前步骤: {result2.get('current_step')}")
    print(f"分析报告长度: {len(result2.get('financial_analysis', ''))} 字符")
    print("-" * 50)

    # 示例3: 综合分析
    print("\n示例3: 综合财务分析")
    result3 = await runner.analyze(
        company_name="招商银行股份有限公司",
        financial_documents=[],  # 实际使用时添加真实文档路径
        user_prompt="进行全面的财务分析，特别关注风险管理"
    )

    print(f"分析完成，当前步骤: {result3.get('current_step')}")
    print(f"分析报告长度: {len(result3.get('financial_analysis', ''))} 字符")
    print("-" * 50)

    print("\n示例执行完毕！")


if __name__ == "__main__":
    asyncio.run(example_usage())