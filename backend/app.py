from flask import Flask
from flask_cors import CORS
from models import init_db
from routes import api_bp
from scheduler import start_scheduler

app = Flask(__name__)
CORS(app)

# 注册 API 蓝图
app.register_blueprint(api_bp, url_prefix='/api')

# 初始化数据库表（如果不存在则创建）
with app.app_context():
    init_db()

# 启动定时任务
scheduler = start_scheduler()


@app.route('/api/health', methods=['GET'])
def health():
    return {'status': 'ok', 'message': '项目进度跟踪系统运行中'}


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
