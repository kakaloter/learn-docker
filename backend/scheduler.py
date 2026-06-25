from datetime import date, datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import redis

from config import Config
from models import SessionLocal, Project, EmailLog
from email_service import send_reminder_email

# Redis 连接，用于邮件去重缓存
redis_client = redis.Redis(
    host=Config.REDIS_HOST,
    port=Config.REDIS_PORT,
    db=Config.REDIS_DB,
    decode_responses=True
)

# 提前提醒天数
REMINDER_DAYS_BEFORE = 30


def check_payment_reminders():
    """
    定时任务：扫描所有项目，对满足条件的付款日期发送提醒邮件。
    逻辑：
    - 解析每个项目的 expected_payment_dates（按行拆分）
    - 筛选出“今天之后”的所有付款日期
    - 取其中最早的一个作为本次提醒目标
    - 对该日期计算 reminder_date = payment_date - 30天
    - 如果 today >= reminder_date：
      - 检查 Redis 去重 key
      - 发送提醒邮件
      - 写入 email_logs
      - 写入 Redis key（TTL 24小时）
    """
    today = date.today()
    print(f"[定时任务] 开始扫描付款提醒，今日：{today}")

    db = SessionLocal()
    try:
        projects = db.query(Project).all()
        sent_count = 0

        for project in projects:
            if not project.expected_payment_dates:
                continue
            if not project.contact_email:
                continue

            # 按行解析付款日期和金额，筛选出“今天之后”的付款计划
            future_payments = []  # [(payment_date, amount_str), ...]
            lines = project.expected_payment_dates.strip().split('\n')
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                # 解析格式：YYYY-MM-DD  XX元
                try:
                    parts = line.split()
                    if len(parts) >= 2:
                        date_str = parts[0]
                        payment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                        amount_str = parts[1]  # 金额部分，如 "10290元"
                        
                        # 只保留今天之后的付款计划
                        if payment_date > today:
                            future_payments.append((payment_date, amount_str))
                    else:
                        print(f"[定时任务] 格式错误，跳过：{line}，项目：{project.project_name}")
                        continue
                except ValueError:
                    print(f"[定时任务] 日期格式错误，跳过：{line}，项目：{project.project_name}")
                    continue

            # 如果没有未来付款计划，跳过该项目
            if not future_payments:
                continue

            # 取最早的付款计划（即今天之后最近的）
            future_payments.sort(key=lambda x: x[0])
            payment_date, amount_str = future_payments[0]

            reminder_date = payment_date - timedelta(days=REMINDER_DAYS_BEFORE)

            # 今天处于提醒窗口内
            if today >= reminder_date:
                # Redis 去重 key：email:{project_id}:{payment_date}:{today}
                cache_key = f"email:{project.id}:{payment_date.isoformat()}:{today.isoformat()}"

                if redis_client.exists(cache_key):
                    print(f"[定时任务] 已发送过，跳过：项目={project.project_name}，付款日期={payment_date}")
                    continue

                # 发送邮件
                success, message = send_reminder_email(
                    contact_email=project.contact_email,
                    contact_person=project.contact_person or '',
                    project_name=project.project_name,
                    payment_date=payment_date.isoformat(),
                    contract_amount=float(project.contract_amount) if project.contract_amount else 0.0,
                    payment_amount=amount_str,  # 本次预计付款金额
                )

                # 写入 email_logs
                log = EmailLog(
                    project_id=project.id,
                    payment_date=payment_date,
                    status='success' if success else 'failed',
                    message=message if not success else None,
                )
                db.add(log)
                db.commit()

                # 写入 Redis 去重 key，24 小时过期
                redis_client.setex(cache_key, 86400, '1')
                sent_count += 1
                print(f"[定时任务] 发送提醒：项目={project.project_name}，付款日期={payment_date}，金额={amount_str}")

        print(f"[定时任务] 扫描完成，今日发送 {sent_count} 封邮件")

    except Exception as e:
        print(f"[定时任务] 出错：{e}")
        db.rollback()
    finally:
        db.close()


def start_scheduler():
    """启动 APScheduler 定时任务"""
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        check_payment_reminders,
        trigger=CronTrigger(hour=Config.SCHEDULER_HOUR, minute=Config.SCHEDULER_MINUTE),
        id='payment_reminder',
        name='付款提醒邮件定时任务',
        replace_existing=True,
    )
    scheduler.start()
    print(f"[Scheduler] 已启动，每天 {Config.SCHEDULER_HOUR:02d}:{Config.SCHEDULER_MINUTE:02d} 执行付款提醒扫描")
    return scheduler
