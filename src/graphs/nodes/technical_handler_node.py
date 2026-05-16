"""
⑤ 技术问题处理节点
功能：处理技术问题，搜索解决方案并生成回复
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient, SearchClient
from graphs.state import TechnicalHandlerInput, TechnicalHandlerOutput


def technical_handler_node(
    state: TechnicalHandlerInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> TechnicalHandlerOutput:
    """
    title: 技术问题处理
    desc: 分析技术问题，搜索相关解决方案，生成步骤化指导
    
    Args:
        state: 节点输入，包含清洗后的工单文本
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        技术支持回复内容和解决步骤
    """
    # 获取上下文
    ctx = runtime.context
    
    # 1. 使用Web Search搜索相关解决方案
    search_client = SearchClient(ctx=ctx)
    search_response = search_client.web_search(
        query=state.cleaned_text,
        count=5,
        need_summary=True
    )
    
    # 整理搜索结果
    search_results_text = "【相关解决方案搜索结果】\n"
    if search_response.web_items:
        for idx, item in enumerate(search_response.web_items, 1):
            search_results_text += f"\n{idx}. {item.title}\n"
            search_results_text += f"   来源: {item.site_name}\n"
            if item.snippet:
                search_results_text += f"   摘要: {item.snippet[:200]}\n"
    else:
        search_results_text += "暂无相关搜索结果\n"
    
    if search_response.summary:
        search_results_text += f"\n【AI总结】\n{search_response.summary}\n"
    
    # 2. 读取LLM配置文件
    cfg_file = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/technical_handler_llm_cfg.json")
    )
    
    with open(cfg_file, 'r', encoding='utf-8') as fd:
        llm_cfg = json.load(fd)
    
    # 获取配置参数
    llm_config = llm_cfg.get("config", {})
    sp_template = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 使用jinja2渲染提示词
    up_tpl = Template(up_template)
    user_prompt = up_tpl.render({
        "cleaned_text": state.cleaned_text,
        "search_results": search_results_text
    })
    
    # 3. 初始化LLM客户端
    llm_client = LLMClient(ctx=ctx)
    
    # 构建消息
    messages = [
        SystemMessage(content=sp_template),
        HumanMessage(content=user_prompt)
    ]
    
    # 调用LLM
    response = llm_client.invoke(
        messages=messages,
        model=llm_config.get("model", "doubao-seed-2-0-lite-260215"),
        temperature=llm_config.get("temperature", 0.3),
        top_p=llm_config.get("top_p", 0.95),
        max_completion_tokens=llm_config.get("max_completion_tokens", 1500),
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
                "reply_content": "您好，我们已收到您的技术问题反馈，正在为您查找解决方案，请稍候。",
                "solution_steps": ["请联系客服获取详细帮助"]
            }
    
    return TechnicalHandlerOutput(
        reply_content=result.get("reply_content", ""),
        solution_steps=result.get("solution_steps", [])
    )
