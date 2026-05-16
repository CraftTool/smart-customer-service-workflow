# 智能客服工单分类与自动回复

## 项目概述
- **名称**: 智能客服工单分类与自动回复系统
- **功能**: 自动识别客户工单意图（退款/技术问题/投诉/咨询），并生成相应的回复内容，实现客服工单的智能化处理。

## 节点清单

| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|-------|---------|------|---------|---------|---------|
| ticket_preprocess | `nodes/ticket_preprocess_node.py` | task | 工单预处理：清洗文本、提取客户信息 | - | - |
| intent_classify | `nodes/intent_classify_node.py` | agent | 意图识别：分析工单意图类型和置信度 | - | `config/intent_classify_llm_cfg.json` |
| should_route_by_intent | `graph.py` | condition | 意图路由：根据意图类型分发到对应分支 | "退款处理"→refund_handler<br>"技术问题处理"→technical_handler<br>"投诉处理"→complaint_handler<br>"咨询处理"→inquiry_handler | - |
| refund_handler | `nodes/refund_handler_node.py` | agent | 退款处理：生成退款回复 | - | `config/refund_handler_llm_cfg.json` |
| technical_handler | `nodes/technical_handler_node.py` | agent | 技术问题处理：搜索解决方案并生成步骤化指导 | - | `config/technical_handler_llm_cfg.json` |
| complaint_handler | `nodes/complaint_handler_node.py` | agent | 投诉处理：生成道歉信并发送邮件通知 | - | `config/complaint_handler_llm_cfg.json` |
| inquiry_handler | `nodes/inquiry_handler_node.py` | agent | 咨询处理：生成咨询回复 | - | `config/inquiry_handler_llm_cfg.json` |
| result_format | `nodes/result_format_node.py` | task | 结果格式化：统一输出结构 | - | - |

**类型说明**: task(任务节点) / agent(大模型节点) / condition(条件分支节点)

## 子图清单
本项目暂无子图。

## 技能使用

### 大语言模型 (LLM)
- **节点**: intent_classify, refund_handler, technical_handler, complaint_handler, inquiry_handler
- **用途**: 意图识别、回复内容生成、解决方案整理、道歉信撰写
- **模型配置**:
  - `intent_classify`: doubao-seed-2-0-lite-260215 (温度0.1，确定性优先)
  - `refund_handler`: doubao-seed-2-0-lite-260215 (温度0.3)
  - `technical_handler`: doubao-seed-2-0-lite-260215 (温度0.3)
  - `complaint_handler`: doubao-seed-2-0-pro-260215 (温度0.5，高质量道歉信)
  - `inquiry_handler`: doubao-seed-2-0-lite-260215 (温度0.5)

### Web搜索 (Web Search)
- **节点**: technical_handler
- **用途**: 搜索技术问题的相关解决方案
- **API**: SearchClient.web_search()

### 邮件发送 (Email)
- **节点**: complaint_handler
- **用途**: 发送投诉升级邮件通知客服经理
- **API**: SMTP_SSL (通过集成凭证获取配置)

## 工作流架构

```
输入: 工单文本 + 客户信息
         │
         ▼
  ┌────────────────┐
  │ ① 工单预处理   │
  └────────┬───────┘
           │
           ▼
  ┌────────────────┐
  │ ② 意图识别     │
  └────────┬───────┘
           │
           ▼
  ┌────────────────┐
  │ ③ 意图路由     │
  └────────┬───────┘
           │
   ┌───────┼───────┬───────┐
   │       │       │       │
   ▼       ▼       ▼       ▼
┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐
│④退款│ │⑤技术│ │⑥投诉│ │⑦咨询│
└──┬──┘ └──┬──┘ └──┬──┘ └──┬──┘
   │       │       │       │
   └───────┼───────┼───────┘
           │       │
           ▼       ▼
  ┌────────────────┐
  │ ⑧ 结果格式化   │
  └────────┬───────┘
           │
           ▼
输出: 回复内容 + 处理动作
```

## 意图分类体系

1. **refund（退款）**
   - 触发词: 退款、退钱、退货、取消订单、扣款异常
   - 动作: 生成退款回复

2. **technical（技术问题）**
   - 触发词: 报错、bug、闪退、打不开、500、白屏
   - 动作: Web搜索解决方案 + 生成步骤化指导

3. **complaint（投诉）**
   - 触发词: 投诉、差评、不满意、态度差、维权
   - 动作: 生成道歉信 + 发送邮件通知

4. **inquiry（咨询）**
   - 触发词: 请问、咨询、怎么、如何、费用、功能
   - 动作: 直接生成答案

## 输出示例

### 退款路径输出
```json
{
  "ticket_id": "TK-20250604123456",
  "intent": "refund",
  "confidence": 0.95,
  "reply_content": "尊敬的用户您好，已为您提交退款申请（编号：REF-12345），预计3个工作日内原路返回，请留意查收。",
  "refund_processed": true,
  "response_time_ms": 1234
}
```

### 投诉路径输出
```json
{
  "ticket_id": "TK-20250604123456",
  "intent": "complaint",
  "confidence": 0.88,
  "reply_content": "非常抱歉给您带来不好的体验...",
  "escalated": true,
  "apology_sent": true,
  "escalation_info": {
    "notified_staff": "customer_service_manager@company.com",
    "ticket_priority": "high"
  },
  "response_time_ms": 2345
}
```

## 测试用例

### 测试输入
```json
{
  "ticket_text": "你好，我想申请退款，订单号是TK20250601001，商品质量有问题",
  "customer_name": "张三"
}
```

### 预期流程
1. 预处理 → 清洗文本，提取订单号
2. 意图识别 → refund (置信度 > 0.9)
3. 路由 → 退款处理分支
4. 退款处理 → 生成退款回复
5. 格式化 → 输出最终结果

## 环境变量
- `COZE_WORKSPACE_PATH`: 项目工作目录路径
- `integration-email-imap-smtp`: 邮件服务集成凭证（自动获取）

## 依赖包
- langgraph: 工作流编排框架
- langchain-core: 消息类型定义
- coze-coding-dev-sdk: LLM和Web Search客户端
- coze-coding-utils: 运行时上下文工具
- coze_workload_identity: 集成凭证获取
- jinja2: 提示词模板渲染
