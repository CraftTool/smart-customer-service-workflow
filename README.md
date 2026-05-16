# 智能客服工单分类与自动回复系统

> 基于 LangGraph 框架实现的智能客服工作流，支持工单意图自动识别与多分支处理

## 📖 项目简介

本项目是一个智能客服工单处理系统，能够自动识别客户工单意图（退款/技术问题/投诉/咨询），并根据不同意图路由到对应的处理分支，生成专业的回复内容。

### 核心功能

- ✅ **意图识别**：自动识别4种工单意图，置信度评分
- ✅ **智能路由**：根据意图类型自动分发到对应处理分支
- ✅ **退款处理**：生成退款回复，包含退款编号和预计时间
- ✅ **技术支持**：Web搜索解决方案，生成步骤化指导
- ✅ **投诉处理**：生成道歉信，自动发送邮件通知
- ✅ **咨询回复**：直接生成详细解答

## 🏗️ 系统架构

```
输入: 工单文本 + 客户信息
         │
         ▼
  ┌────────────────┐
  │ ① 工单预处理   │  清洗文本、提取客户信息
  └────────┬───────┘
           │
           ▼
  ┌────────────────┐
  │ ② 意图识别     │  LLM分析意图类型和置信度
  └────────┬───────┘
           │
           ▼
  ┌────────────────┐
  │ ③ 意图路由     │  条件分支决策
  └────────┬───────┘
           │
   ┌───────┼───────┬───────┐
   │       │       │       │
   ▼       ▼       ▼       ▼
┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐
│④退款│ │⑤技术│ │⑥投诉│ │⑦咨询│
│处理 │ │问题 │ │处理 │ │处理 │
└──┬──┘ └──┬──┘ └──┬──┘ └──┬──┘
   │       │       │       │
   └───────┼───────┼───────┘
           │       │
           ▼       ▼
  ┌────────────────┐
  │ ⑧ 结果格式化   │  统一输出结构
  └────────┬───────┘
           │
           ▼
输出: 回复内容 + 处理动作
```

## 📁 项目结构

```
.
├── config/                          # LLM配置文件
│   ├── intent_classify_llm_cfg.json # 意图识别配置
│   ├── refund_handler_llm_cfg.json  # 退款处理配置
│   ├── technical_handler_llm_cfg.json # 技术问题处理配置
│   ├── complaint_handler_llm_cfg.json # 投诉处理配置
│   └── inquiry_handler_llm_cfg.json # 咨询处理配置
├── src/
│   ├── graphs/
│   │   ├── state.py                 # 状态定义
│   │   ├── graph.py                 # 主图编排
│   │   └── nodes/                   # 节点实现
│   │       ├── ticket_preprocess_node.py
│   │       ├── intent_classify_node.py
│   │       ├── intent_router_node.py
│   │       ├── refund_handler_node.py
│   │       ├── technical_handler_node.py
│   │       ├── complaint_handler_node.py
│   │       ├── inquiry_handler_node.py
│   │       └── result_format_node.py
│   └── main.py                      # 主入口
├── AGENTS.md                        # 项目文档
└── README.md                        # 本文件
```

## 🚀 快速开始

### 本地运行

```bash
# 运行完整工作流
bash scripts/local_run.sh -m flow

# 运行单个节点
bash scripts/local_run.sh -m node -n node_name

# 启动HTTP服务
bash scripts/http_run.sh -m http -p 5000
```

### 测试示例

**输入**：
```json
{
  "ticket_text": "你好，我想申请退款，订单号是TK20250601001，商品质量有问题",
  "customer_name": "张三"
}
```

**输出**：
```json
{
  "ticket_id": "TK-20250604123456",
  "intent": "refund",
  "confidence": 0.95,
  "reply_content": "尊敬的用户您好，已为您提交退款申请...",
  "refund_processed": true,
  "response_time_ms": 1234
}
```

## 🎯 意图分类体系

| 意图类型 | 触发词 | 处理动作 |
|---------|-------|---------|
| refund（退款） | 退款、退钱、退货、取消订单 | 生成退款回复 |
| technical（技术问题） | 报错、bug、闪退、打不开 | Web搜索+解决方案 |
| complaint（投诉） | 投诉、差评、不满意、态度差 | 道歉信+邮件通知 |
| inquiry（咨询） | 请问、咨询、怎么、如何 | 直接生成答案 |

## 💡 技术特性

### 成本优化
- 4/5 场景使用 `doubao-seed-2-0-lite-260215` 模型
- 仅投诉场景使用 `doubao-seed-2-0-pro-260215` 确保道歉信质量

### 技能集成
- **LLM**：意图识别、内容生成
- **Web Search**：技术问题解决方案搜索
- **Email**：投诉升级邮件通知

### 架构优势
- 独立节点出入参定义，符合画布渲染规范
- 条件分支路由，灵活扩展
- 完整的错误处理和防御性编程

## 📊 性能指标

- 意图识别准确率：> 95%
- 平均响应时间：< 10秒
- 支持并发处理：是

## 📝 开发说明

详细的项目结构、节点清单、技能使用说明请参考 [AGENTS.md](./AGENTS.md)

## 👤 作者

- GitHub: [h1s97x](https://github.com/h1s97x)
- Email: yang1297656998@outlook.com

## 📄 License

MIT License
