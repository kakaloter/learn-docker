import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import Config


def send_reminder_email(contact_email, contact_person, project_name, payment_date, contract_amount, payment_amount):
    """
    发送付款提醒邮件
    :param contact_email: 收件人邮箱
    :param contact_person: 联系人姓名
    :param project_name: 项目名称
    :param payment_date: 付款日期（字符串）
    :param contract_amount: 合同金额
    :param payment_amount: 本次预计付款金额（如 "10290元"）
    :return: (success: bool, message: str)
    """
    subject = f"【项目付款提醒】{project_name} - 预计付款日期 {payment_date}"

    body = f"""您好 {contact_person}，

您负责的项目「{project_name}」有一笔款项预计于 {payment_date} 支付，
合同金额：{contract_amount} 元。
本次预计付款金额：{payment_amount}

请提前做好验收、开具发票等付款准备工作。

此邮件由项目进度跟踪系统自动发送，请勿回复。
"""

    msg = MIMEMultipart()
    msg['From'] = Config.SMTP_USER
    msg['To'] = contact_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        if Config.SMTP_USE_SSL:
            server = smtplib.SMTP_SSL(Config.SMTP_HOST, Config.SMTP_PORT, timeout=30)
        else:
            server = smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=30)
            server.starttls()

        server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
        server.sendmail(Config.SMTP_USER, [contact_email], msg.as_string())
        server.quit()
        print(f"[邮件] 成功发送至 {contact_email}，项目：{project_name}，付款日期：{payment_date}")
        return True, "发送成功"
    except Exception as e:
        error_msg = str(e)
        print(f"[邮件] 发送失败：{error_msg}，项目：{project_name}，付款日期：{payment_date}")
        return False, error_msg
