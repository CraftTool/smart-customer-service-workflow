"""
智能客服工单分类与自动回复 - 状态定义
定义全局状态、图输入输出、以及8个节点的独立Input/Output类
"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


# ==================== 全局状态定义 ====================
class GlobalState(BaseModel):
    """全局状态：工单处理过程中的所有数据"""
    # 原始输入
    ticket_text: str = Field(default="", description="原始工单文本")
    customer_name: str = Field(default="", description="客户姓名")
    
    # 预处理结果
    cleaned_text: str = Field(default="", description="清洗后的工单文本")
    customer_info: Dict[str, Any] = Field(default_factory=dict, description="客户信息字典")
    
    # 意图识别结果
    intent: str = Field(default="", description="识别的意图类型：refund/technical/complaint/inquiry")
    confidence: float = Field(default=0.0, description="意图识别置信度")
    
    # 各分支处理结果
    reply_content: str = Field(default="", description="生成的回复内容")
    refund_processed: bool = Field(default=False, description="退款是否已处理")
    solution_steps: List[str] = Field(default_factory=list, description="技术问题的解决步骤")
    escalated: bool = Field(default=False, description="是否已升级人工")
    apology_sent: bool = Field(default=False, description="道歉信是否已发送")
    escalation_info: Dict[str, Any] = Field(default_factory=dict, description="升级信息")
    
    # 最终结果
    final_result: Dict[str, Any] = Field(default_factory=dict, description="最终输出结果")


# ==================== 图输入输出定义 ====================
class GraphInput(BaseModel):
    """工作流输入参数"""
    ticket_text: str = Field(..., description="工单文本内容")
    customer_name: str = Field(..., description="客户姓名")


class GraphOutput(BaseModel):
    """工作流输出参数"""
    final_result: Dict[str, Any] = Field(..., description="最终处理结果")


# ==================== 节点输入输出定义 ====================

# ① 工单预处理节点
class TicketPreprocessInput(BaseModel):
    """工单预处理节点输入"""
    ticket_text: str = Field(..., description="原始工单文本")
    customer_name: str = Field(..., description="客户姓名")


class TicketPreprocessOutput(BaseModel):
    """工单预处理节点输出"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")
    customer_info: Dict[str, Any] = Field(..., description="客户信息字典")


# ② 意图识别节点
class IntentClassifyInput(BaseModel):
    """意图识别节点输入"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")


class IntentClassifyOutput(BaseModel):
    """意图识别节点输出"""
    intent: str = Field(..., description="识别的意图：refund/technical/complaint/inquiry")
    confidence: float = Field(..., description="置信度（0-1）")


# ③ 意图路由节点（条件分支）
class IntentRouterInput(BaseModel):
    """意图路由节点输入"""
    intent: str = Field(..., description="识别的意图")


# ④ 退款处理节点
class RefundHandlerInput(BaseModel):
    """退款处理节点输入"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")
    customer_info: Dict[str, Any] = Field(..., description="客户信息")


class RefundHandlerOutput(BaseModel):
    """退款处理节点输出"""
    reply_content: str = Field(..., description="退款回复内容")
    refund_processed: bool = Field(..., description="退款是否已处理")


# ⑤ 技术问题处理节点
class TechnicalHandlerInput(BaseModel):
    """技术问题处理节点输入"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")


class TechnicalHandlerOutput(BaseModel):
    """技术问题处理节点输出"""
    reply_content: str = Field(..., description="技术支持回复内容")
    solution_steps: List[str] = Field(..., description="解决步骤列表")


# ⑥ 投诉处理节点
class ComplaintHandlerInput(BaseModel):
    """投诉处理节点输入"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")
    customer_info: Dict[str, Any] = Field(..., description="客户信息")


class ComplaintHandlerOutput(BaseModel):
    """投诉处理节点输出"""
    reply_content: str = Field(..., description="道歉信内容")
    escalated: bool = Field(..., description="是否已升级人工")
    apology_sent: bool = Field(..., description="道歉信是否已发送")


# ⑦ 咨询处理节点
class InquiryHandlerInput(BaseModel):
    """咨询处理节点输入"""
    cleaned_text: str = Field(..., description="清洗后的工单文本")


class InquiryHandlerOutput(BaseModel):
    """咨询处理节点输出"""
    reply_content: str = Field(..., description="咨询回复内容")


# ⑧ 结果格式化节点
class ResultFormatInput(BaseModel):
    """结果格式化节点输入"""
    intent: str = Field(..., description="意图类型")
    confidence: float = Field(..., description="置信度")
    reply_content: str = Field(..., description="回复内容")
    refund_processed: bool = Field(default=False, description="退款是否已处理")
    solution_steps: List[str] = Field(default_factory=list, description="解决步骤")
    escalated: bool = Field(default=False, description="是否已升级")
    apology_sent: bool = Field(default=False, description="道歉信是否已发送")


class ResultFormatOutput(BaseModel):
    """结果格式化节点输出"""
    final_result: Dict[str, Any] = Field(..., description="最终结果JSON")
