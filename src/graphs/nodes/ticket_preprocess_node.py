"""
① 工单预处理节点
功能：清洗/格式化工单文本，提取客户信息
"""
import re
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import TicketPreprocessInput, TicketPreprocessOutput


def ticket_preprocess_node(
    state: TicketPreprocessInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> TicketPreprocessOutput:
    """
    title: 工单预处理
    desc: 清洗工单文本，去除无效字符，提取客户信息
    
    Args:
        state: 节点输入，包含原始工单文本和客户姓名
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        清洗后的文本和客户信息字典
    """
    # 获取上下文
    ctx = runtime.context
    
    # 清洗工单文本
    cleaned_text = state.ticket_text
    
    # 去除多余的空白字符
    cleaned_text = re.sub(r'\s+', ' ', cleaned_text)
    
    # 去除特殊字符（保留中文、英文、数字、基本标点）
    # 允许的字符：中文、英文、数字、空格、基本标点
    allowed_chars = r'[\w\s\u4e00-\u9fa5\u3000-\u303f\uff00-\uffef\-@#$%&*+=.,!?;:\"\'()\[\]]'
    cleaned_text = re.sub(r'[^' + allowed_chars[1:-1] + ']', '', cleaned_text)
    
    # 去除首尾空格
    cleaned_text = cleaned_text.strip()
    
    # 提取客户信息
    customer_info = {
        "name": state.customer_name,
        "original_text_length": len(state.ticket_text),
        "cleaned_text_length": len(cleaned_text)
    }
    
    # 提取可能的订单号（假设订单号格式为：字母+数字，如TK20250101001）
    order_pattern = r'[A-Z]{2}\d{9,}'
    order_matches = re.findall(order_pattern, state.ticket_text)
    if order_matches:
        customer_info["order_id"] = order_matches[0]
    
    # 提取可能的联系方式（手机号）
    phone_pattern = r'1[3-9]\d{9}'
    phone_matches = re.findall(phone_pattern, state.ticket_text)
    if phone_matches:
        customer_info["phone"] = phone_matches[0]
    
    # 提取可能的邮箱
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    email_matches = re.findall(email_pattern, state.ticket_text)
    if email_matches:
        customer_info["email"] = email_matches[0]
    
    return TicketPreprocessOutput(
        cleaned_text=cleaned_text,
        customer_info=customer_info
    )
