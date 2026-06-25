from sqlalchemy import create_engine, Column, Integer, String, DECIMAL, Text, Date, TIMESTAMP, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
from config import Config

Base = declarative_base()

engine = create_engine(Config.SQLALCHEMY_DATABASE_URI, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(bind=engine)


class Project(Base):
    __tablename__ = 'projects'

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_code = Column(String(50), nullable=True)
    project_name = Column(String(100), nullable=False)
    budget = Column(DECIMAL(12, 2), default=0.00)
    phase = Column(String(50), default='未开始')
    approval_date = Column(Date, nullable=True)
    contract_sign_date = Column(Date, nullable=True)
    contract_amount = Column(DECIMAL(12, 2), default=0.00)
    expected_payment_dates = Column(Text, nullable=True)
    contact_person = Column(String(50), nullable=True)
    contact_email = Column(String(100), nullable=True)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    email_logs = relationship('EmailLog', back_populates='project', cascade='all, delete-orphan')
    change_logs = relationship('ChangeLog', back_populates='project', cascade='all, delete-orphan', order_by='ChangeLog.created_at.desc()')

    def to_dict(self):
        return {
            'id': self.id,
            'project_code': self.project_code or '',
            'project_name': self.project_name,
            'budget': float(self.budget) if self.budget else 0.0,
            'phase': self.phase,
            'approval_date': self.approval_date.isoformat() if self.approval_date else None,
            'contract_sign_date': self.contract_sign_date.isoformat() if self.contract_sign_date else None,
            'contract_amount': float(self.contract_amount) if self.contract_amount else 0.0,
            'expected_payment_dates': self.expected_payment_dates or '',
            'contact_person': self.contact_person,
            'contact_email': self.contact_email,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class EmailLog(Base):
    __tablename__ = 'email_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey('projects.id'), nullable=False)
    payment_date = Column(Date, nullable=False)
    sent_at = Column(TIMESTAMP, default=datetime.utcnow)
    status = Column(String(20), default='success')
    message = Column(Text, nullable=True)

    project = relationship('Project', back_populates='email_logs')

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'project_name': self.project.project_name if self.project else '',
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'status': self.status,
            'message': self.message,
        }


class ChangeLog(Base):
    __tablename__ = 'change_logs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey('projects.id'), nullable=False)
    changed_fields = Column(Text, nullable=False)  # JSON 字符串，记录变更的字段
    change_reason = Column(Text, nullable=True)  # 变更理由
    changed_by = Column(String(50), nullable=True)  # 操作人（可选）
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    project = relationship('Project', back_populates='change_logs')

    def to_dict(self):
        import json
        return {
            'id': self.id,
            'project_id': self.project_id,
            'project_name': self.project.project_name if self.project else '',
            'changed_fields': json.loads(self.changed_fields) if self.changed_fields else {},
            'change_reason': self.change_reason,
            'changed_by': self.changed_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


def init_db():
    Base.metadata.create_all(engine)
