import json
from datetime import date, datetime, timedelta
from flask import Blueprint, request, jsonify
import redis

from config import Config
from models import SessionLocal, Project, EmailLog, ChangeLog
from email_service import send_reminder_email

api_bp = Blueprint('api', __name__)

# Redis 连接
redis_client = redis.Redis(
    host=Config.REDIS_HOST,
    port=Config.REDIS_PORT,
    db=Config.REDIS_DB,
    decode_responses=True
)

CACHE_KEY_PROJECTS = 'cache:projects:list'
CACHE_TTL = 60  # 秒


def _clear_projects_cache():
    """清除项目列表缓存"""
    redis_client.delete(CACHE_KEY_PROJECTS)


def _parse_date(date_str):
    """解析日期字符串，返回 date 对象或 None"""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return None


# ---------- 项目 CRUD ----------

@api_bp.route('/projects', methods=['GET'])
def get_projects():
    """获取所有项目（优先读 Redis 缓存）"""
    cached = redis_client.get(CACHE_KEY_PROJECTS)
    if cached:
        print("[缓存] 命中 projects 列表缓存")
        return jsonify(json.loads(cached))

    print("[缓存] 未命中，查询 MySQL")
    db = SessionLocal()
    try:
        projects = db.query(Project).order_by(Project.id.desc()).all()
        result = [p.to_dict() for p in projects]
        redis_client.setex(CACHE_KEY_PROJECTS, CACHE_TTL, json.dumps(result))
        return jsonify(result)
    finally:
        db.close()


@api_bp.route('/projects/<int:project_id>', methods=['GET'])
def get_project(project_id):
    """获取单个项目详情"""
    db = SessionLocal()
    try:
        project = db.query(Project).get(project_id)
        if not project:
            return jsonify({'error': '项目不存在'}), 404
        return jsonify(project.to_dict())
    finally:
        db.close()


@api_bp.route('/projects', methods=['POST'])
def create_project():
    """新增项目"""
    data = request.get_json()
    db = SessionLocal()
    try:
        project = Project(
            project_code=data.get('project_code', ''),
            project_name=data.get('project_name', ''),
            budget=float(data.get('budget', 0)),
            phase=data.get('phase', '未开始'),
            approval_date=_parse_date(data.get('approval_date')),
            contract_sign_date=_parse_date(data.get('contract_sign_date')),
            contract_amount=float(data.get('contract_amount', 0)),
            expected_payment_dates=data.get('expected_payment_dates', ''),
            contact_person=data.get('contact_person'),
            contact_email=data.get('contact_email'),
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        _clear_projects_cache()
        return jsonify(project.to_dict()), 201
    finally:
        db.close()


@api_bp.route('/projects/<int:project_id>', methods=['PUT'])
def update_project(project_id):
    """修改项目"""
    data = request.get_json()
    db = SessionLocal()
    try:
        project = db.query(Project).get(project_id)
        if not project:
            return jsonify({'error': '项目不存在'}), 404

        # 记录变更前的值
        old_values = {
            'project_code': project.project_code,
            'project_name': project.project_name,
            'budget': float(project.budget) if project.budget else 0.0,
            'phase': project.phase,
            'approval_date': project.approval_date.isoformat() if project.approval_date else None,
            'contract_sign_date': project.contract_sign_date.isoformat() if project.contract_sign_date else None,
            'contract_amount': float(project.contract_amount) if project.contract_amount else 0.0,
            'expected_payment_dates': project.expected_payment_dates or '',
            'contact_person': project.contact_person,
            'contact_email': project.contact_email,
        }

        changed_fields = {}

        if 'project_code' in data and data['project_code'] != old_values['project_code']:
            project.project_code = data['project_code']
            changed_fields['project_code'] = {'old': old_values['project_code'], 'new': data['project_code']}
        if 'project_name' in data and data['project_name'] != old_values['project_name']:
            project.project_name = data['project_name']
            changed_fields['project_name'] = {'old': old_values['project_name'], 'new': data['project_name']}
        if 'budget' in data and float(data['budget']) != old_values['budget']:
            project.budget = float(data['budget'])
            changed_fields['budget'] = {'old': old_values['budget'], 'new': float(data['budget'])}
        if 'phase' in data and data['phase'] != old_values['phase']:
            project.phase = data['phase']
            changed_fields['phase'] = {'old': old_values['phase'], 'new': data['phase']}
        if 'approval_date' in data:
            new_date = _parse_date(data['approval_date'])
            new_date_str = new_date.isoformat() if new_date else None
            if new_date_str != old_values['approval_date']:
                project.approval_date = new_date
                changed_fields['approval_date'] = {'old': old_values['approval_date'], 'new': new_date_str}
        if 'contract_sign_date' in data:
            new_date = _parse_date(data['contract_sign_date'])
            new_date_str = new_date.isoformat() if new_date else None
            if new_date_str != old_values['contract_sign_date']:
                project.contract_sign_date = new_date
                changed_fields['contract_sign_date'] = {'old': old_values['contract_sign_date'], 'new': new_date_str}
        if 'contract_amount' in data and float(data['contract_amount']) != old_values['contract_amount']:
            project.contract_amount = float(data['contract_amount'])
            changed_fields['contract_amount'] = {'old': old_values['contract_amount'], 'new': float(data['contract_amount'])}
        if 'expected_payment_dates' in data and data['expected_payment_dates'] != old_values['expected_payment_dates']:
            project.expected_payment_dates = data['expected_payment_dates']
            changed_fields['expected_payment_dates'] = {'old': old_values['expected_payment_dates'], 'new': data['expected_payment_dates']}
        if 'contact_person' in data and data['contact_person'] != old_values['contact_person']:
            project.contact_person = data['contact_person']
            changed_fields['contact_person'] = {'old': old_values['contact_person'], 'new': data['contact_person']}
        if 'contact_email' in data and data['contact_email'] != old_values['contact_email']:
            project.contact_email = data['contact_email']
            changed_fields['contact_email'] = {'old': old_values['contact_email'], 'new': data['contact_email']}

        # 如果有变更，写入 change_logs
        if changed_fields:
            import json
            change_log = ChangeLog(
                project_id=project.id,
                changed_fields=json.dumps(changed_fields, ensure_ascii=False),
                change_reason=data.get('change_reason', ''),
                changed_by=data.get('changed_by', ''),
            )
            db.add(change_log)

        db.commit()
        db.refresh(project)
        _clear_projects_cache()
        return jsonify(project.to_dict())
    finally:
        db.close()


@api_bp.route('/projects/<int:project_id>', methods=['DELETE'])
def delete_project(project_id):
    """删除项目"""
    db = SessionLocal()
    try:
        project = db.query(Project).get(project_id)
        if not project:
            return jsonify({'error': '项目不存在'}), 404
        db.delete(project)
        db.commit()
        _clear_projects_cache()
        return jsonify({'message': '删除成功'})
    finally:
        db.close()


# ---------- 访问计数（Redis） ----------

@api_bp.route('/projects/<int:project_id>/views', methods=['GET'])
def get_views(project_id):
    """获取项目查看次数"""
    key = f"views:{project_id}"
    count = redis_client.get(key)
    return jsonify({'project_id': project_id, 'views': int(count) if count else 0})


@api_bp.route('/projects/<int:project_id>/views', methods=['POST'])
def increment_views(project_id):
    """增加项目查看次数"""
    key = f"views:{project_id}"
    count = redis_client.incr(key)
    return jsonify({'project_id': project_id, 'views': count})


# ---------- 邮件发送记录 ----------

@api_bp.route('/email-logs', methods=['GET'])
def get_email_logs():
    """查看邮件发送记录"""
    project_id = request.args.get('project_id', type=int)
    db = SessionLocal()
    try:
        query = db.query(EmailLog).order_by(EmailLog.sent_at.desc())
        if project_id:
            query = query.filter(EmailLog.project_id == project_id)
        logs = query.limit(100).all()
        return jsonify([log.to_dict() for log in logs])
    finally:
        db.close()


@api_bp.route('/change-logs', methods=['GET'])
def get_change_logs():
    """查看项目变更日志"""
    project_id = request.args.get('project_id', type=int)
    if not project_id:
        return jsonify({'error': '请提供 project_id 参数'}), 400
    db = SessionLocal()
    try:
        logs = db.query(ChangeLog).filter(ChangeLog.project_id == project_id).order_by(ChangeLog.created_at.desc()).limit(100).all()
        return jsonify([log.to_dict() for log in logs])
    finally:
        db.close()


@api_bp.route('/projects/<int:project_id>/test-email', methods=['POST'])
def send_test_email(project_id):
    """手动触发发送测试邮件（使用今天之后最近的付款日期）"""
    db = SessionLocal()
    try:
        project = db.query(Project).get(project_id)
        if not project:
            return jsonify({'error': '项目不存在'}), 404
        if not project.contact_email:
            return jsonify({'error': '项目没有联系人邮箱'}), 400

        # 筛选出“今天之后”的所有付款计划，取最近的一个
        from datetime import date
        today = date.today()
        future_payments = []
        
        if project.expected_payment_dates:
            lines = project.expected_payment_dates.strip().split('\n')
            for line in lines:
                line = line.strip()
                if line:
                    parts = line.split()
                    if len(parts) >= 2:
                        date_str = parts[0]
                        payment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                        amount_str = parts[1]  # 金额部分
                        
                        # 只保留今天之后的付款计划
                        if payment_date > today:
                            future_payments.append((payment_date, amount_str))

        # 如果没有未来付款计划，返回错误
        if not future_payments:
            return jsonify({'error': '该项目没有今天之后的付款计划'}), 400

        # 按日期排序，取最早的（即今天之后最近的）
        future_payments.sort(key=lambda x: x[0])
        payment_date, payment_amount = future_payments[0]
        payment_date_str = payment_date.isoformat()

        success, message = send_reminder_email(
            contact_email=project.contact_email,
            contact_person=project.contact_person or '',
            project_name=project.project_name,
            payment_date=payment_date_str,
            contract_amount=float(project.contract_amount) if project.contract_amount else 0.0,
            payment_amount=payment_amount,  # 本次预计付款金额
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

        return jsonify({
            'success': success,
            'message': message,
            'email': project.contact_email,
            'payment_date': payment_date_str,
            'payment_amount': payment_amount,
        })
    finally:
        db.close()
