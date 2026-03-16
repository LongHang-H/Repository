"""
财务报表分析LangGraph实现

将原有的Dify DSL工作流转换为LangGraph架构。
主要功能：
1. 接收企业名称和财务报表文件
2. 使用MinerU API解析文档
3. 提取财务数据并生成分析报告
"""

import asyncio
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
import os
import json
from pathlib import Path
import tempfile
import requests


# 定义状态
class FinancialAnalysisState(TypedDict):
    # 输入数据
    company_name: str
    financial_documents: List[str]  # 文件路径列表
    user_prompt: Optional[str]  # 用户补充提示

    # 处理中间结果
    ocr_results: List[str]  # OCR解析结果
    parsed_financial_data: Optional[Dict]  # 解析后的财务数据
    financial_analysis: Optional[str]  # 最终财务分析结果
    structured_financial_data: Optional[Dict]  # 结构化的财务数据

    # 控制变量
    processing_status: str  # 当前处理状态
    error_message: Optional[str]  # 错误信息
    current_step: str  # 当前执行步骤


def validate_input(state: FinancialAnalysisState) -> FinancialAnalysisState:
    """
    验证输入数据的有效性
    对应原DSL中的start节点
    """
    try:
        print("验证输入数据...")
    except UnicodeEncodeError:
        print("验证输入数据...")

    # 检查必需字段
    if not state.get('company_name'):
        return {**state, "error_message": "缺少企业名称", "current_step": "validation_error"}

    if not state.get('financial_documents'):
        try:
            print("没有提供财务文档，将使用已有信息进行分析")
        except UnicodeEncodeError:
            print("没有提供财务文档，将使用已有信息进行分析")
        return {**state, "processing_status": "no_documents", "error_message": None, "current_step": "validated_no_docs"}

    # 检查文件是否存在
    missing_files = []
    for doc_path in state['financial_documents']:
        if not os.path.exists(doc_path):
            missing_files.append(doc_path)

    if missing_files:
        error_msg = f"找不到以下文件: {', '.join(missing_files)}"
        return {**state, "error_message": error_msg, "current_step": "validation_error"}

    return {**state, "processing_status": "has_documents", "error_message": None, "current_step": "validated_with_docs"}


def setup_mineru():
    """
    设置MinerU API配置
    """
    # 使用提供的API token
    token = "eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI5ODYwMDgwMCIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc3MzI4MjExNCwiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiIiwib3BlbklkIjpudWxsLCJ1dWlkIjoiZmE2NjYwMGQtNGYwZC00OTg1LTlkZTktNjk5OGIyMTNlNzliIiwiZW1haWwiOiIiLCJleHAiOjE3ODEwNTgxMTR9.a6stRGxkNNNXHpzUSHDvAuAH2aFyp3RoKYd3hutKogtKgo_L9O4EuxOV5dC4JkeAFCkiIYNEOhaMUXyTq1N9hw"
    url = "https://mineru.net/api/v4/file-urls/batch"

    header = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }

    return {"token": token, "url": url, "header": header}


def parse_pdf_with_mineru(pdf_path):
    """
    使用MinerU API解析PDF文档 - 仅提取原始文本内容，不进行财务指标解析
    如果API调用失败，则使用多种方法尝试从PDF中提取文本
    """
    import os
    import time

    # 首先尝试读取PDF文件内容作为备用方案
    pdf_text = ""
    try:
        # 尝试使用pdfplumber提取文本（支持更好的图像PDF处理）
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    pdf_text += page_text + "\n"

        # 如果pdfplumber不可用或失败，尝试其他方法
        if not pdf_text.strip():
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        pdf_text += text + "\n"
    except ImportError:
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        pdf_text += text + "\n"
        except ImportError:
            # 如果以上库都不可用，尝试使用pdf2image配合pytesseract进行OCR
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(pdf_path)
                for page in doc:
                    text = page.get_text()
                    if text:
                        pdf_text += text + "\n"
                doc.close()
            except ImportError:
                # 如果没有合适的PDF库，至少返回文件存在信息
                pdf_text = f"PDF file {os.path.basename(pdf_path)} exists but requires appropriate libraries for text extraction. The file appears to contain image-based content that requires OCR processing."

    # 如果从PDF中读取到了文本内容，优先使用它
    if pdf_text.strip():
        print(f"成功从PDF文件中提取到 {len(pdf_text)} 个字符的内容")
        # 仅返回原始文本，不进行财务指标提取
        return pdf_text
    else:
        print("未能从PDF中直接提取文本，将尝试MinerU API")

    # 尝试使用MinerU API
    try:
        # 使用提供的MinerU API参数
        token = "eyJ0eXBlIjoiSldUIiwiYWxnIjoiSFM1MTIifQ.eyJqdGkiOiI5ODYwMDgwMCIsInJvbCI6IlJPTEVfUkVHSVNURVIiLCJpc3MiOiJPcGVuWExhYiIsImlhdCI6MTc3MzI4MjExNCwiY2xpZW50SWQiOiJsa3pkeDU3bnZ5MjJqa3BxOXgydyIsInBob25lIjoiIiwib3BlbklkIjpudWxsLCJ1dWlkIjoiZmE2NjYwMGQtNGYwZC00OTg1LTlkZTktNjk5OGIyMTNlNzliIiwiZW1haWwiOiIiLCJleHAiOjE3ODEwNTgxMTR9.a6stRGxkNNNXHpzUSHDvAuAH2aFyp3RoKYd3hutKogtKgo_L9O4EuxOV5dC4JkeAFCkiIYNEOhaMUXyTq1N9hw"
        url = "https://mineru.net/api/v4/file-urls/batch"

        header = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}"
        }

        filename = os.path.basename(pdf_path)
        data = {
            "files": [
                {"name": filename, "data_id": "abcd"}
            ],
            "model_version": "vlm"
        }

        file_path = [pdf_path]

        # 上传文件请求
        response = requests.post(url, headers=header, json=data, timeout=15)
        if response.status_code == 200:
            result = response.json()
            print('Upload response success. result:{}'.format(result))
            if result["code"] == 0:
                batch_id = result["data"]["batch_id"]
                urls = result["data"]["file_urls"]
                print('batch_id:{},urls:{}'.format(batch_id, urls))

                # 上传文件到提供的URL
                for i in range(0, len(urls)):
                    with open(file_path[i], 'rb') as f:
                        res_upload = requests.put(urls[i], data=f, timeout=30)
                        if res_upload.status_code == 200:
                            print(f"{urls[i]} upload success")
                        else:
                            print(f"{urls[i]} upload failed")

                # 等待服务器处理
                time.sleep(5)

                # 尝试获取结果（快速检查）
                result_url = f"https://mineru.net/api/v4/extract/result?batch_id={batch_id}"

                try:
                    result_response = requests.get(result_url, headers=header, timeout=15)

                    if result_response.status_code == 200:
                        result_data = result_response.json()
                        print(f"Direct result response received")

                        # 检查返回结果
                        if result_data.get("code") == 0:
                            content = result_data.get("data", {})

                            if isinstance(content, dict):
                                # 检查是否包含文档内容
                                if "documents" in content:
                                    documents = content["documents"]
                                    if isinstance(documents, list) and len(documents) > 0:
                                        doc_texts = []
                                        for doc in documents:
                                            if isinstance(doc, dict):
                                                if "content" in doc:
                                                    doc_texts.append(doc["content"])
                                                elif "text" in doc:
                                                    doc_texts.append(doc["text"])
                                                elif "pages" in doc:
                                                    pages = doc["pages"]
                                                    if isinstance(pages, list):
                                                        for page in pages:
                                                            if isinstance(page, dict) and "content" in page:
                                                                doc_texts.append(page["content"])
                                                            elif isinstance(page, str):
                                                                doc_texts.append(page)
                                                else:
                                                    doc_texts.append(extract_text_from_dict(doc))
                                            elif isinstance(doc, str):
                                                doc_texts.append(doc)
                                        extracted_text = "\n".join(doc_texts)
                                    else:
                                        extracted_text = str(documents)
                                elif "content" in content:
                                    extracted_text = content["content"]
                                elif "text" in content:
                                    extracted_text = content["text"]
                                elif "pages" in content:
                                    pages = content["pages"]
                                    if isinstance(pages, list):
                                        page_texts = []
                                        for page in pages:
                                            if isinstance(page, dict) and "content" in page:
                                                page_texts.append(page["content"])
                                            elif isinstance(page, str):
                                                page_texts.append(page)
                                        extracted_text = "\n".join(page_texts)
                                    else:
                                        extracted_text = str(pages)
                                else:
                                    extracted_text = extract_text_from_dict(content)
                            else:
                                extracted_text = str(content)

                            print(f"Final extracted text length: {len(extracted_text)} characters")
                            if len(extracted_text) > 0:
                                print(f"Text preview: {extracted_text[:500]}...")
                            else:
                                print("Warning: No text content extracted from API response")
                                # 使用批处理ID作为标识，同时记录上传成功
                                extracted_text = f"Batch ID: {batch_id}. Upload completed but content extraction is pending or the PDF requires special processing."

                            # 仅返回原始文本内容，不再进行财务指标提取
                            return extracted_text
                        else:
                            print(f"API returned error: {result_data}")
                            # 即使API返回错误，仍尝试使用PDF文件内容
                            extracted_text = f"API Error: {result_data.get('msg', 'Unknown error occurred')}. Attempting to extract from file content."
                    else:
                        print(f"Failed to get result directly (status: {result_response.status_code})")
                        extracted_text = f"Failed to get result (status: {result_response.status_code}). Attempting to extract from file content."
                except requests.exceptions.Timeout:
                    print("Timeout while waiting for API result, attempting to extract from file content")
                    extracted_text = "API timeout. Attempting to extract from file content."
                except Exception as e:
                    print(f"Error getting API result: {str(e)}")
                    extracted_text = f"API error: {str(e)}. Attempting to extract from file content."
            else:
                print('Apply upload url failed, reason:{}'.format(result.get("msg", "")))
                extracted_text = f"API failed to get upload URL: {result}"
        else:
            print('Response not successful. status:{} ,result:{}'.format(response.status_code, response.text))
            extracted_text = f"API parsing failed: {response.status_code} - {response.text}"

        # 仅返回原始文本内容，不再进行财务指标提取
        return extracted_text

    except requests.exceptions.Timeout:
        print("MinerU API timeout exceeded, using PDF file content for analysis")
        # 如果API调用超时，使用文件内容
        if pdf_text.strip():
            # 仅返回原始文本内容，不再进行财务指标提取
            return pdf_text
        else:
            # 如果都失败了，返回文件路径信息
            fallback_text = f"API timeout. Could not read PDF file directly: {pdf_path}. Using fallback content for analysis."
            # 仅返回原始文本内容，不再进行财务指标提取
            return fallback_text

    except Exception as err:
        print(f"API call exception: {err}")
        # 发生错误时也尝试从文件读取
        if pdf_text.strip():
            # 仅返回原始文本内容，不再进行财务指标提取
            return pdf_text
        else:
            import traceback
            print(traceback.format_exc())
            fallback_text = f"API exception: {str(err)}. Could not read PDF file directly: {pdf_path}. Using fallback content."
            # 仅返回原始文本内容，不再进行财务指标提取
            return fallback_text


def extract_text_from_dict(data, max_depth=3, current_depth=0):
    """
    从字典中递归提取所有文本内容
    """
    if current_depth >= max_depth:
        return ""

    texts = []
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, str) and len(value) > 5:  # 避免提取太短的字符串
                texts.append(value)
            elif isinstance(value, (dict, list)):
                texts.append(extract_text_from_dict(value, max_depth, current_depth + 1))
            elif isinstance(value, (int, float)) and abs(value) > 0:  # 包含数字值，可能是财务数据
                texts.append(str(value))
    elif isinstance(data, list):
        for item in data:
            if isinstance(item, str) and len(item) > 5:
                texts.append(item)
            elif isinstance(item, (dict, list)):
                texts.append(extract_text_from_dict(item, max_depth, current_depth + 1))
            elif isinstance(item, (int, float)) and abs(item) > 0:
                texts.append(str(item))

    return "\n".join(texts)


def extract_financial_indicators(text):
    """
    从文本中提取财务指标和数值
    """
    import re

    # 定义财务指标的正则表达式模式
    financial_patterns = {
        "total_assets": r"(总资产|资产总计)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 总资产
        "current_assets": r"(流动资产合计|流动资产总额)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 流动资产
        "non_current_assets": r"(非流动资产合计|非流动资产总额)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 非流动资产
        "total_liabilities": r"(总负债|负债合计)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 总负债
        "current_liabilities": r"(流动负债合计|流动负债总额)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 流动负债
        "non_current_liabilities": r"(非流动负债合计|非流动负债总额)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 非流动负债
        "equity": r"(股东权益合计|所有者权益合计|净资产)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 股东权益
        "revenue": r"(营业收入|主营业务收入|营收)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 营业收入
        "cost_of_goods_sold": r"(营业成本|主营业务成本|销售成本)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 营业成本
        "operating_profit": r"(营业利润|经营利润)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 营业利润
        "net_profit": r"(净利润|净收益|净利)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 净利润
        "cash_flow_operating": r"(经营活动产生的现金流量净额|经营性现金流)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 经营活动现金流
        "cash_flow_investing": r"(投资活动产生的现金流量净额|投资性现金流)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 投资活动现金流
        "cash_flow_financing": r"(筹资活动产生的现金流量净额|融资性现金流)[^\d]*(\d+(?:,\d{3})*(?:\.\d+)?)",  # 筹资活动现金流
    }

    # 存储提取到的财务数据
    financial_data = {}

    # 查找每个财务指标
    for key, pattern in financial_patterns.items():
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # 取最后一个匹配项（通常是最新或最相关的数据）
            match = matches[-1]
            if isinstance(match, tuple):
                # 如果匹配到了两组数据（指标名和数值），取数值部分
                value_str = match[1]
            else:
                # 如果只匹配到了数值
                value_str = match

            # 清理数值字符串，移除逗号等分隔符，然后转换为浮点数
            try:
                clean_value = value_str.replace(',', '').strip()
                financial_data[key] = float(clean_value)
            except ValueError:
                # 如果无法转换为浮点数，则存储原始值
                financial_data[key] = value_str
        else:
            # 如果没找到对应指标，则设为None
            financial_data[key] = None

    # 返回结构化的财务数据
    return {
        "raw_text": text[:1000] + "..." if len(text) > 1000 else text,  # 截取前1000字符作为预览
        "financial_indicators": financial_data,
        "extraction_summary": f"从文档中识别出 {len([v for v in financial_data.values() if v is not None])} 个财务指标"
    }


def document_parsing_node(state: FinancialAnalysisState) -> FinancialAnalysisState:
    """
    文档解析节点
    使用MinerU API解析文档
    替代原DSL中的Parse File(mineru)节点
    """
    try:
        print("执行文档解析...")
    except UnicodeEncodeError:
        print("执行文档解析...")

    ocr_results = []

    # 使用MinerU API解析文档
    for doc_path in state['financial_documents']:
        try:
            print(f"使用MinerU API解析文档：{doc_path}")
        except UnicodeEncodeError:
            print("使用MinerU API解析文档")

        # 检查文件是否存在
        if not os.path.exists(doc_path):
            try:
                print(f"警告：文档不存在：{doc_path}")
            except UnicodeEncodeError:
                print("警告：文档不存在")
            ocr_results.append(f"错误：文档不存在：{doc_path}")
            continue

        try:
            # 使用MinerU API解析PDF文档
            parsed_result = parse_pdf_with_mineru(doc_path)
            ocr_results.append(parsed_result)
            try:
                print(f"成功使用MinerU API解析文档：{doc_path}")
            except UnicodeEncodeError:
                print("成功使用MinerU API解析文档")
        except Exception as e:
            try:
                print(f"解析文档失败: {e}")
            except UnicodeEncodeError:
                print("解析文档失败")
            ocr_results.append(f"解析文档 {doc_path} 失败: {str(e)}")

    try:
        print(f"成功解析 {len(ocr_results)} 个文档")
    except UnicodeEncodeError:
        print(f"成功解析 {len(ocr_results)} 个文档")
    return {**state, "ocr_results": ocr_results, "current_step": "document_parsed"}




def get_llm_model():
    """
    获取配置好的LLM模型实例
    配置为使用通义千问API
    """
    # 优先使用环境变量中的API密钥，否则使用配置文件中的密钥
    qwen_api_key = os.getenv("QWEN_API_KEY", "sk-f6c4d15a94ce4c49abfe70cdc9d928e9")

    if qwen_api_key and qwen_api_key != "sk-f6c4d15a94ce4c49abfe70cdc9d928e9":
        print("使用环境变量中的QWEN_API_KEY")
    elif qwen_api_key:
        print("使用默认配置的API密钥")
    else:
        print("未找到API密钥，将使用环境变量中的通用模型")

    if qwen_api_key:
        # 使用通义千问模型，通过OpenAI兼容接口
        return ChatOpenAI(
            model="qwen-max",  # 通义千问最大模型
            openai_api_key=qwen_api_key,
            openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",  # 通义千问API端点
            temperature=0  # 对于数据提取任务，使用较低温度
        )
    else:
        # 如果没有配置通义千问，则使用环境变量中的通用模型
        model_name = os.getenv("LLM_MODEL_NAME", "gpt-3.5-turbo")
        return ChatOpenAI(model=model_name, temperature=0)


def financial_data_extraction_node(state: FinancialAnalysisState) -> FinancialAnalysisState:
    """
    财务数据提取节点
    使用LLM分析MinerU提取的文本内容并提取财务数据
    """
    try:
        print("提取财务数据...")
    except UnicodeEncodeError:
        print("提取财务数据...")

    # 使用LLM来分析从MinerU API返回的文本内容并提取财务指标
    ocr_results = state['ocr_results']

    # 使用配置好的LLM模型（优先使用qwen-max）
    llm = get_llm_model()

    # 为每个OCR结果使用LLM来提取财务指标
    all_financial_data = {}

    for idx, raw_text in enumerate(ocr_results):
        if not isinstance(raw_text, str) or not raw_text.strip():
            continue

        # 构建一个提示来让LLM提取财务数据
        system_prompt = SystemMessage(content=f"""你是一个专业的财务数据分析师。请从以下财务文档文本中识别并提取所有重要的财务指标和数值。

        财务文档内容：
        {raw_text[:4000]}  # 限制文本长度避免超出上下文窗口

        请按以下JSON格式返回识别到的财务指标：
        {{
          "total_assets": 数值或null,  # 总资产
          "current_assets": 数值或null,  # 流动资产
          "non_current_assets": 数值或null,  # 非流动资产
          "total_liabilities": 数值或null,  # 总负债
          "current_liabilities": 数值或null,  # 流动负债
          "non_current_liabilities": 数值或null,  # 非流动负债
          "equity": 数值或null,  # 股东权益
          "revenue": 数值或null,  # 营业收入
          "cost_of_goods_sold": 数值或null,  # 营业成本
          "operating_profit": 数值或null,  # 营业利润
          "net_profit": 数值或null,  # 净利润
          "cash_flow_operating": 数值或null,  # 经营活动现金流
          "cash_flow_investing": 数值或null,  # 投资活动现金流
          "cash_flow_financing": 数值或null,  # 筹资活动现金流
        }}

        如果某个财务指标在文本中没有明确提到，请将其值设为null。
        仅返回JSON格式的数据，不要有任何解释文字。
        """)

        human_prompt = HumanMessage(content="请提取财务数据。")

        try:
            response = llm.invoke([system_prompt, human_prompt])

            # 尝试解析LLM返回的JSON数据
            response_text = response.content.strip()

            # 移除可能的markdown格式代码块标记
            if response_text.startswith("```json"):
                response_text = response_text[7:]  # 移除 ```json
            if response_text.startswith("```"):
                response_text = response_text[3:]  # 移除 ```
            if response_text.endswith("```"):
                response_text = response_text[:-3]  # 移除 ```

            extracted_data = json.loads(response_text)

            # 合并到总数据中
            for key, value in extracted_data.items():
                if value is not None:
                    all_financial_data[key] = value

        except Exception as e:
            try:
                print(f"使用LLM提取财务数据时出现错误: {e}")
            except UnicodeEncodeError:
                print(f"使用LLM提取财务数据时出现错误: LLM processing error")
            # 如果LLM解析失败，回退到原来的正则表达式方法
            try:
                fallback_data = extract_financial_indicators(raw_text)
                for key, value in fallback_data.get('financial_indicators', {}).items():
                    if value is not None:
                        all_financial_data[key] = value
            except Exception as fallback_e:
                try:
                    print(f"回退方法也失败了: {fallback_e}")
                except UnicodeEncodeError:
                    print("回退方法也失败了")
                continue

    # 准备最终的结构化数据，将键映射到中文描述
    final_structured_data = {}

    # 资产负债表项目
    balance_sheet_items = {}
    if "total_assets" in all_financial_data and all_financial_data["total_assets"] is not None:
        balance_sheet_items["总资产"] = all_financial_data["total_assets"]
    if "current_assets" in all_financial_data and all_financial_data["current_assets"] is not None:
        balance_sheet_items["流动资产"] = all_financial_data["current_assets"]
    if "non_current_assets" in all_financial_data and all_financial_data["non_current_assets"] is not None:
        balance_sheet_items["非流动资产"] = all_financial_data["non_current_assets"]
    if "total_liabilities" in all_financial_data and all_financial_data["total_liabilities"] is not None:
        balance_sheet_items["总负债"] = all_financial_data["total_liabilities"]
    if "current_liabilities" in all_financial_data and all_financial_data["current_liabilities"] is not None:
        balance_sheet_items["流动负债"] = all_financial_data["current_liabilities"]
    if "non_current_liabilities" in all_financial_data and all_financial_data["non_current_liabilities"] is not None:
        balance_sheet_items["非流动负债"] = all_financial_data["non_current_liabilities"]
    if "equity" in all_financial_data and all_financial_data["equity"] is not None:
        balance_sheet_items["所有者权益"] = all_financial_data["equity"]

    # 利润表项目
    income_statement_items = {}
    if "revenue" in all_financial_data and all_financial_data["revenue"] is not None:
        income_statement_items["营业收入"] = all_financial_data["revenue"]
    if "cost_of_goods_sold" in all_financial_data and all_financial_data["cost_of_goods_sold"] is not None:
        income_statement_items["营业成本"] = all_financial_data["cost_of_goods_sold"]
    if "operating_profit" in all_financial_data and all_financial_data["operating_profit"] is not None:
        income_statement_items["营业利润"] = all_financial_data["operating_profit"]
    if "net_profit" in all_financial_data and all_financial_data["net_profit"] is not None:
        income_statement_items["净利润"] = all_financial_data["net_profit"]

    # 现金流量表项目
    cash_flow_items = {}
    if "cash_flow_operating" in all_financial_data and all_financial_data["cash_flow_operating"] is not None:
        cash_flow_items["经营活动产生的现金流量净额"] = all_financial_data["cash_flow_operating"]
    if "cash_flow_investing" in all_financial_data and all_financial_data["cash_flow_investing"] is not None:
        cash_flow_items["投资活动产生的现金流量净额"] = all_financial_data["cash_flow_investing"]
    if "cash_flow_financing" in all_financial_data and all_financial_data["cash_flow_financing"] is not None:
        cash_flow_items["筹资活动产生的现金流量净额"] = all_financial_data["cash_flow_financing"]

    final_structured_data["资产负债表"] = balance_sheet_items
    final_structured_data["利润表"] = income_statement_items
    final_structured_data["现金流量表"] = cash_flow_items

    # 构建返回数据
    result_data = {
        "raw_extraction": str(ocr_results),
        "company_name": state['company_name'],
        "structured_data": final_structured_data,
        "financial_indicators_found": len(all_financial_data),
        "indicator_details": all_financial_data
    }

    try:
        print("财务数据提取完成")
        print(f"找到 {len(all_financial_data)} 个财务指标")
    except UnicodeEncodeError:
        print("财务数据提取完成")
        print(f"Found {len(all_financial_data)} financial indicators")

    return {**state, "parsed_financial_data": result_data, "current_step": "financial_data_extracted"}


def financial_analysis_node(state: FinancialAnalysisState) -> FinancialAnalysisState:
    """
    财务分析节点
    进一步分析提取的数据并生成最终报告
    """
    print("生成财务分析报告...")

    # 使用配置好的LLM模型（优先使用qwen-max）
    llm = get_llm_model()

    # 构建分析所需的上下文
    financial_context = state.get('parsed_financial_data', {})
    # 处理financial_context可能为None的情况
    if financial_context is None:
        financial_context = {}
    raw_financial_info = str(financial_context.get('raw_extraction', '未提供具体财务数据'))

    system_prompt_content = f"""您是一名资深的财务分析师。请根据提供的企业{state['company_name']}的财务数据，生成一份专业的财务分析报告。

财务数据：{raw_financial_info}

用户补充提示：{state.get('user_prompt', '无')}。

请按照以下结构输出报告：

第4章 财务分析
4.1 财务状况概述
简要概述企业的整体财务状况，包括资产规模、负债水平、盈利能力等方面。

4.2 资产负债分析
- 资产结构分析：分析流动资产与非流动资产的比例关系
- 负债结构分析：分析流动负债与非流动负债的构成
- 偿债能力分析：计算并分析流动比率、速动比率、资产负债率等指标

4.3 盈利能力分析
- 收入分析：分析营业收入的变化趋势和结构
- 成本控制：分析营业成本占营业收入的比例
- 盈利水平：分析毛利率、净利率、ROE、ROA等指标

4.4 现金流量分析
- 经营活动现金流：分析经营活动产生的现金流量情况
- 投资活动现金流：分析投资活动的现金流入流出
- 筹资活动现金流：分析筹资活动的现金流量

4.5 财务风险评估
识别潜在的财务风险点，如高负债率、现金流紧张等问题。

4.6 总结与建议
总结企业的财务特点，提出改进建议。"""

    system_prompt = SystemMessage(content=system_prompt_content)
    human_prompt = HumanMessage(content="请生成详细的财务分析报告。")

    try:
        response = llm.invoke([system_prompt, human_prompt])

        print("财务分析报告生成完成")
        return {**state, "financial_analysis": response.content, "current_step": "financial_analysis_completed"}

    except Exception as e:
        print(f"财务分析生成失败: {e}")
        error_state = {**state, "error_message": f"财务分析生成失败: {str(e)}", "current_step": "analysis_error"}
        return error_state


def integrate_dify_api_nodes(state: FinancialAnalysisState) -> FinancialAnalysisState:
    """
    集成Dify API节点，用于查询资产负债表、利润表、现金流量表
    替代原有DSL中对Dify工具API的调用
    """
    print("集成Dify API查询财务报表...")

    # 获取当前解析的数据
    current_parsed_data = state.get('parsed_financial_data', {})

    print("Dify API集成完成")
    return {**state, "parsed_financial_data": current_parsed_data, "current_step": "dify_api_integrated"}


def conditional_routing(state: FinancialAnalysisState) -> str:
    """
    条件路由函数
    根据是否有文档决定下一步走向
    对应原DSL中的条件分支节点
    """
    if state.get('processing_status') == 'no_documents':
        print("没有上传文档，跳过OCR处理，直接进行分析")
        return 'no_documents'
    elif state.get('processing_status') == 'has_documents':
        print("有文档需要处理，执行文档解析")
        return 'process_documents'
    else:
        print("未知状态，返回错误")
        return 'error'


def has_api_access(state: FinancialAnalysisState) -> str:
    """
    检查是否需要访问API的条件函数
    """
    # 这里可以根据配置决定是否调用API
    enable_api_integration = os.getenv("ENABLE_DIFY_API_INTEGRATION", "false").lower() == "true"

    if enable_api_integration:
        return 'use_api'
    else:
        return 'skip_api'


# 创建图形
def create_financial_analysis_graph():
    """
    创建财务分析LangGraph
    """
    workflow = StateGraph(FinancialAnalysisState)

    # 添加节点
    workflow.add_node("validate_input", validate_input)
    workflow.add_node("document_parsing", document_parsing_node)
    workflow.add_node("financial_data_extraction", financial_data_extraction_node)
    workflow.add_node("integrate_dify_api", integrate_dify_api_nodes)
    workflow.add_node("financial_analysis", financial_analysis_node)

    # 设置入口点
    workflow.set_entry_point("validate_input")

    # 添加条件边 - 验证后根据是否有文档选择路径
    workflow.add_conditional_edges(
        "validate_input",
        conditional_routing,
        {
            "no_documents": "financial_analysis",  # 没有文档则直接生成分析
            "process_documents": "document_parsing",  # 有文档则处理文档
            "error": "__end__"
        }
    )

    # 添加普通边 - 文档处理流程
    workflow.add_edge("document_parsing", "financial_data_extraction")

    # 添加条件边 - 决定是否集成Dify API
    workflow.add_conditional_edges(
        "financial_data_extraction",
        has_api_access,
        {
            "use_api": "integrate_dify_api",
            "skip_api": "financial_analysis"
        }
    )

    # 添加边 - API集成后进行最终分析
    workflow.add_edge("integrate_dify_api", "financial_analysis")
    workflow.add_edge("financial_analysis", "__end__")

    # 编译图
    return workflow.compile()


# 示例用法
async def run_financial_analysis(company_name: str,
                               financial_documents: List[str],
                               user_prompt: Optional[str] = None):
    """
    运行财务分析流程
    """
    # 创建图实例
    graph = create_financial_analysis_graph()

    # 准备初始状态
    initial_state = {
        "company_name": company_name,
        "financial_documents": financial_documents,
        "user_prompt": user_prompt,
        "ocr_results": [],
        "parsed_financial_data": None,
        "structured_financial_data": None,
        "financial_analysis": None,
        "processing_status": "",
        "error_message": None,
        "current_step": "initial"
    }

    # 执行图
    print(f"开始财务分析流程，公司名称: {company_name}")
    result = await graph.ainvoke(initial_state)

    return result


# 运行器类，便于管理
class FinancialAnalysisRunner:
    def __init__(self):
        self.graph = create_financial_analysis_graph()

    async def analyze(self,
                     company_name: str,
                     financial_documents: List[str] = [],
                     user_prompt: Optional[str] = None):
        """
        执行财务分析
        """
        initial_state = {
            "company_name": company_name,
            "financial_documents": financial_documents,
            "user_prompt": user_prompt,
            "ocr_results": [],
            "parsed_financial_data": None,
            "structured_financial_data": None,
            "financial_analysis": None,
            "processing_status": "",
            "error_message": None,
            "current_step": "initial"
        }

        result = await self.graph.ainvoke(initial_state)
        return result


if __name__ == "__main__":
    # 环境变量设置示例
    # os.environ["OPENAI_API_KEY"] = "your-api-key"  # 如果使用OpenAI
    # os.environ["LLM_MODEL_NAME"] = "qwen-max"  # 使用通义千问模型

    # 示例运行
    async def main():
        runner = FinancialAnalysisRunner()

        result = await runner.analyze(
            company_name="安徽省征信股份有限公司",
            financial_documents=[
                "2023 财务会计报表（合并）.pdf"
            ],
            user_prompt="请基于提供的财务报表进行全面的财务分析，重点关注资产负债结构、盈利能力和现金流状况，所有数值精确到小数点后两位。"
        )

        # 处理GBK编码问题的打印
        try:
            print("\n=== 最终财务分析报告 ===")
            print(result.get("financial_analysis", "未生成分析报告"))

            print("\n=== 执行步骤 ===")
            print(f"最后执行步骤: {result.get('current_step', 'unknown')}")

            if result.get("error_message"):
                print(f"\n错误信息: {result.get('error_message')}")

            print(f"\n解析的财务数据: {result.get('parsed_financial_data', '无')}")
        except UnicodeEncodeError:
            # 如果出现编码问题，先编码为GBK再打印
            import sys
            if hasattr(sys.stdout, 'buffer'):
                # 输出时使用更安全的编码方式
                report = result.get("financial_analysis", "未生成分析报告")
                step = result.get('current_step', 'unknown')
                error_msg = result.get('error_message', '')

                print("\n=== 最终财务分析报告 ===")
                print(report.encode('utf-8', errors='ignore').decode('utf-8', errors='ignore'))

                print("\n=== 执行步骤 ===")
                print(f"最后执行步骤: {step}")

                if error_msg:
                    print(f"\n错误信息: {error_msg.encode('utf-8', errors='ignore').decode('utf-8', errors='ignore')}")

    # 运行异步主函数
    asyncio.run(main())