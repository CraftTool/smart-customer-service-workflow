"""
智能客服工单分类与自动回复 - 主图编排
实现8节点工作流：预处理 → 意图识别 → 4路分支处理 → 结果格式化
"""
from langgraph.graph import StateGraph, END
from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
    IntentRouterInput
)
from graphs.nodes.ticket_preprocess_node import ticket_preprocess_node
from graphs.nodes.intent_classify_node import intent_classify_node
from graphs.nodes.intent_router_node import intent_router_node
from graphs.nodes.refund_handler_node import refund_handler_node
from graphs.nodes.technical_handler_node import technical_handler_node
from graphs.nodes.complaint_handler_node import complaint_handler_node
from graphs.nodes.inquiry_handler_node import inquiry_handler_node
from graphs.nodes.result_format_node import result_format_node


# ==================== 条件路由函数 ====================
def should_route_by_intent(state: IntentRouterInput) -> str:
    """
    title: 意图路由决策
    desc: 根据意图类型决定后续处理分支
    
    Args:
        state: 包含意图类型的输入
    
    Returns:
        分支名称
    """
    INTENT_MAP = {
        "refund": "退款处理",
        "technical": "技术问题处理",
        "complaint": "投诉处理",
        "inquiry": "咨询处理"
    }
    return INTENT_MAP.get(state.intent, "咨询处理")


# ==================== 主图编排 ====================
# 创建状态图
builder = StateGraph(
    GlobalState,
    input_schema=GraphInput,
    output_schema=GraphOutput
)

# ==================== 添加节点 ====================

# ① 工单预处理节点（Task节点）
builder.add_node("ticket_preprocess", ticket_preprocess_node)

# ② 意图识别节点（Agent节点）
builder.add_node(
    "intent_classify",
    intent_classify_node,
    metadata={
        "type": "agent",
        "llm_cfg": "config/intent_classify_llm_cfg.json"
    }
)

# ③ 意图路由节点（Condition节点）- 不需要add_node，在add_conditional_edges中直接使用

# ④ 退款处理节点（Agent节点）
builder.add_node(
    "refund_handler",
    refund_handler_node,
    metadata={
        "type": "agent",
        "llm_cfg": "config/refund_handler_llm_cfg.json"
    }
)

# ⑤ 技术问题处理节点（Agent节点 + Web Search）
builder.add_node(
    "technical_handler",
    technical_handler_node,
    metadata={
        "type": "agent",
        "llm_cfg": "config/technical_handler_llm_cfg.json"
    }
)

# ⑥ 投诉处理节点（Agent节点 + Email）
builder.add_node(
    "complaint_handler",
    complaint_handler_node,
    metadata={
        "type": "agent",
        "llm_cfg": "config/complaint_handler_llm_cfg.json"
    }
)

# ⑦ 咨询处理节点（Agent节点）
builder.add_node(
    "inquiry_handler",
    inquiry_handler_node,
    metadata={
        "type": "agent",
        "llm_cfg": "config/inquiry_handler_llm_cfg.json"
    }
)

# ⑧ 结果格式化节点（Task节点）
builder.add_node("result_format", result_format_node)

# ==================== 添加边 ====================

# 设置入口点
builder.set_entry_point("ticket_preprocess")

# 预处理 → 意图识别
builder.add_edge("ticket_preprocess", "intent_classify")

# 意图识别 → 条件路由（4路分支）
builder.add_conditional_edges(
    source="intent_classify",
    path=should_route_by_intent,
    path_map={
        "退款处理": "refund_handler",
        "技术问题处理": "technical_handler",
        "投诉处理": "complaint_handler",
        "咨询处理": "inquiry_handler"
    }
)

# 4个分支 → 结果格式化（汇聚）
builder.add_edge("refund_handler", "result_format")
builder.add_edge("technical_handler", "result_format")
builder.add_edge("complaint_handler", "result_format")
builder.add_edge("inquiry_handler", "result_format")

# 结果格式化 → 结束
builder.add_edge("result_format", END)

# ==================== 编译图 ====================
main_graph = builder.compile()
