"""
⑧ 结果格式化节点
功能：统一格式化输出结果
"""
import time
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from graphs.state import ResultFormatInput, ResultFormatOutput


def result_format_node(
    state: ResultFormatInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ResultFormatOutput:
    """
    title: 结果格式化
    desc: 将各分支的处理结果统一格式化为标准输出结构
    
    Args:
        state: 节点输入，包含意图、置信度、回复内容等
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        格式化后的最终结果
    """
    # 获取上下文
    ctx = runtime.context
    
    # 生成工单ID
    ticket_id = f"TK-{time.strftime('%Y%m%d%H%M%S')}"
    
    # 构建基础结果
    final_result = {
        "ticket_id": ticket_id,
        "intent": state.intent,
        "confidence": state.confidence,
        "reply_content": state.reply_content,
        "response_time_ms": int(time.time() * 1000) % 10000  # 模拟响应时间
    }
    
    # 根据意图类型添加特定字段
    if state.intent == "refund":
        final_result["refund_processed"] = state.refund_processed
    
    elif state.intent == "technical":
        final_result["solution_steps"] = state.solution_steps
    
    elif state.intent == "complaint":
        final_result["escalated"] = state.escalated
        final_result["apology_sent"] = state.apology_sent
        if state.escalated:
            final_result["escalation_info"] = {
                "notified_staff": "customer_service_manager@company.com",
                "ticket_priority": "high"
            }
    
    return ResultFormatOutput(
        final_result=final_result
    )
