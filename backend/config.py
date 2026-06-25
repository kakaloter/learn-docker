import os

class Config:
    # 数据库配置
    DB_HOST = os.environ.get('DB_HOST', 'mysql')
    DB_PORT = int(os.environ.get('DB_PORT', 3306))
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'rootpass')
    DB_NAME = os.environ.get('DB_NAME', 'project_tracker')

    # SQLAlchemy 连接字符串
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        f"?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Redis 配置
    REDIS_HOST = os.environ.get('REDIS_HOST', 'redis')
    REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))
    REDIS_DB = int(os.environ.get('REDIS_DB', 0))

    # SMTP 邮件配置
    SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.yourcompany.com')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 465))
    SMTP_USER = os.environ.get('SMTP_USER', 'yourname@yourcompany.com')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', 'your_smtp_password')
    SMTP_USE_SSL = os.environ.get('SMTP_USE_SSL', 'true').lower() == 'true'

    # 定时任务配置
    SCHEDULER_HOUR = int(os.environ.get('SCHEDULER_HOUR', 9))
    SCHEDULER_MINUTE = int(os.environ.get('SCHEDULER_MINUTE', 0))
