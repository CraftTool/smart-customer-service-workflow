"""
② 意图识别节点
功能：使用LLM识别工单意图类型和置信度
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import IntentClassifyInput, IntentClassifyOutput


def intent_classify_node(
    state: IntentClassifyInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> IntentClassifyOutput:
    """
    title: 意图识别
    desc: 使用LLM分析工单文本，识别客户意图类型和置信度
    
    Args:
        state: 节点输入，包含清洗后的工单文本
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        意图类型和置信度
    """
    # 获取上下文
    ctx = runtime.context
    
    # 读取LLM配置文件
    cfg_file = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/intent_classify_llm_cfg.json")
    )
    
    with open(cfg_file, 'r', encoding='utf-8') as fd:
        llm_cfg = json.load(fd)
    
    # 获取配置参数
    llm_config = llm_cfg.get("config", {})
    sp_template = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 使用jinja2渲染提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({"cleaned_text": state.cleaned_text})
    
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
        temperature=llm_config.get("temperature", 0.1),
        top_p=llm_config.get("top_p", 0.95),
        max_completion_tokens=llm_config.get("max_completion_tokens", 500),
        thinking=llm_config.get("thinking", "disabled")
    )
    
    # 解析响应
    response_text = response.content if isinstance(response.content, str) else str(response.content)
    
    # 提取JSON部分
    try:
        # 尝试直接解析
        result = json.loads(response_text.strip())
    except json.JSONDecodeError:
        # 提取JSON块
        json_start = response_text.find('{')
        json_end = response_text.rfind('}') + 1
        if json_start != -1 and json_end > json_start:
            json_str = response_text[json_start:json_end]
            result = json.loads(json_str)
        else:
            # 默认返回咨询意图
            result = {
                "intent": "inquiry",
                "confidence": 0.5
            }
    
    # 确保返回值有效
    intent = result.get("intent", "inquiry")
    confidence = result.get("confidence", 0.5)
    
    # 验证intent值
    valid_intents = ["refund", "technical", "complaint", "inquiry"]
    if intent not in valid_intents:
        intent = "inquiry"
        confidence = 0.5
    
    # 确保置信度在0-1之间
    confidence = max(0.0, min(1.0, float(confidence)))
    
    return IntentClassifyOutput(
        intent=intent,
        confidence=confidence
    )
