"""
④ 退款处理节点
功能：处理退款请求，生成退款回复
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import RefundHandlerInput, RefundHandlerOutput


def refund_handler_node(
    state: RefundHandlerInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> RefundHandlerOutput:
    """
    title: 退款处理
    desc: 分析退款请求，生成专业的退款回复内容
    
    Args:
        state: 节点输入，包含清洗后的工单文本和客户信息
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        退款回复内容和处理标记
    """
    # 获取上下文
    ctx = runtime.context
    
    # 读取LLM配置文件
    cfg_file = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/refund_handler_llm_cfg.json")
    )
    
    with open(cfg_file, 'r', encoding='utf-8') as fd:
        llm_cfg = json.load(fd)
    
    # 获取配置参数
    llm_config = llm_cfg.get("config", {})
    sp_template = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 准备模板参数
    customer_name = state.customer_info.get("name", "客户")
    customer_info_str = json.dumps(state.customer_info, ensure_ascii=False, indent=2)
    
    # 使用jinja2渲染提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "customer_name": customer_name,
        "customer_info": customer_info_str,
        "cleaned_text": state.cleaned_text
    })
    
    # 初始化LLM客户端
    client = LLMClient(ctx=ctx)
    
    # 构建消息
    messages = [
        SystemMessage(content=sp_template),
        HumanMessage(content=user_prompt)
    ]
    
    # 调用LLM
    response = client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.3),
        top_p=llm_config.get("top_p", 0.95),
        max_completion_tokens=llm_config.get("max_completion_tokens", 800),
        thinking=llm_config.get("thinking", "disabled")
    )
    
    # 解析响应
    response_text = response.content if isinstance(response.content, str) else str(response.content)
    
    # 提取JSON部分
    try:
        result = json.loads(response_text.strip())
    except json.JSONDecodeError:
        json_start = response_text.find('{')
        json_end = response_text.rfind('}') + 1
        if json_start != -1 and json_end > json_start:
            json_str = response_text[json_start:json_end]
            result = json.loads(json_str)
        else:
            result = {
                "reply_content": "尊敬的用户您好，我们已收到您的退款申请，正在为您处理中，请耐心等待。",
                "refund_processed": True
            }
    
    return RefundHandlerOutput(
        reply_content=result.get("reply_content", ""),
        refund_processed=result.get("refund_processed", True)
    )
