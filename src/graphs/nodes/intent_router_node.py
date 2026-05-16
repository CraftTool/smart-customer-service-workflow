"""
③ 意图路由节点
功能：根据意图类型决定后续处理分支
"""
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import IntentRouterInput


def intent_router_node(
    state: IntentRouterInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> str:
    """
    title: 意图路由
    desc: 根据识别的意图类型，路由到对应的处理分支
    
    Args:
        state: 节点输入，包含意图类型
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        分支名称字符串
    """
    # 意图到分支的映射
    INTENT_MAP = {
        "refund": "退款处理",
        "technical": "技术问题处理",
        "complaint": "投诉处理",
        "inquiry": "咨询处理"
    }
    
    # 根据意图返回对应分支，默认为咨询处理
    return INTENT_MAP.get(state.intent, "咨询处理")
