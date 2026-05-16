"""
⑥ 投诉处理节点
功能：处理投诉，生成道歉信并发送邮件通知
"""
import os
import json
from jinja2 import Template
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context
from coze_coding_dev_sdk import LLMClient
from graphs.state import ComplaintHandlerInput, ComplaintHandlerOutput


# 邮件发送函数
def send_escalation_email(
    customer_name: str,
    complaint_content: str,
    reply_content: str
) -> bool:
    """
    发送升级邮件给客服经理
    
    Args:
        customer_name: 客户姓名
        complaint_content: 投诉内容
        reply_content: 回复内容
    
    Returns:
        是否发送成功
    """
    import smtplib
    import ssl
    import json
    from email.mime.text import MIMEText
    from email.header import Header
    from email.utils import formataddr, formatdate, make_msgid
    from coze_workload_identity import Client
    from cozeloop.decorator import observe
    
    try:
        # 获取邮件配置
        client = Client()
        email_credential = client.get_integration_credential("integration-email-imap-smtp")
        email_config = json.loads(email_credential)
        
        # 构建邮件内容
        subject = f"【投诉升级通知】客户 {customer_name} 投诉需人工处理"
        html_content = f"""
        <html>
        <body>
        <h3>投诉升级通知</h3>
        <p><strong>客户姓名：</strong>{customer_name}</p>
        <p><strong>投诉内容：</strong></p>
        <p>{complaint_content}</p>
        <hr>
        <p><strong>系统自动回复：</strong></p>
        <p>{reply_content}</p>
        <hr>
        <p>请尽快跟进处理此投诉。</p>
        </body>
        </html>
        """
        
        msg = MIMEText(html_content, "html", "utf-8")
        msg["From"] = formataddr(("智能客服系统", email_config["account"]))
        msg["Subject"] = Header(subject, "utf-8")
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid()
        
        # 发送邮件（这里使用配置中的账号作为收件人，实际应该发送给客服经理）
        to_addrs = [email_config["account"]]  # 实际应该是客服经理邮箱
        
        ctx_ssl = ssl.create_default_context()
        ctx_ssl.minimum_version = ssl.TLSVersion.TLSv1_2
        
        with smtplib.SMTP_SSL(
            email_config["smtp_server"],
            email_config["smtp_port"],
            context=ctx_ssl,
            timeout=30
        ) as server:
            server.ehlo()
            server.login(email_config["account"], email_config["auth_code"])
            server.sendmail(email_config["account"], to_addrs, msg.as_string())
            server.quit()
        
        return True
    except Exception as e:
        print(f"发送邮件失败: {str(e)}")
        return False


def complaint_handler_node(
    state: ComplaintHandlerInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> ComplaintHandlerOutput:
    """
    title: 投诉处理
    desc: 分析投诉内容，生成道歉信，升级人工并发送邮件通知
    
    Args:
        state: 节点输入，包含清洗后的工单文本和客户信息
        config: 运行配置
        runtime: 运行时上下文
    
    Returns:
        道歉信内容和升级标记
    """
    # 获取上下文
    ctx = runtime.context
    
    # 读取LLM配置文件
    cfg_file = os.path.join(
        os.getenv("COZE_WORKSPACE_PATH", ""),
        config.get("metadata", {}).get("llm_cfg", "config/complaint_handler_llm_cfg.json")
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
        model=llm_config.get("model", "doubao-seed-2-0-pro-260215"),
        temperature=llm_config.get("temperature", 0.5),
        top_p=llm_config.get("top_p", 0.95),
        max_completion_tokens=llm_config.get("max_completion_tokens", 1200),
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
                "reply_content": "尊敬的用户您好，非常抱歉给您带来不好的体验，我们已将您的问题升级至人工客服处理，将尽快为您解决。",
                "escalated": True,
                "apology_sent": True
            }
    
    reply_content = result.get("reply_content", "")
    escalated = result.get("escalated", True)
    
    # 发送升级邮件
    apology_sent = False
    if escalated:
        try:
            apology_sent = send_escalation_email(
                customer_name=customer_name,
                complaint_content=state.cleaned_text,
                reply_content=reply_content
            )
        except Exception as e:
            print(f"邮件发送异常: {str(e)}")
            apology_sent = False
    
    return ComplaintHandlerOutput(
        reply_content=reply_content,
        escalated=escalated,
        apology_sent=apology_sent
    )
