-- 创建 projects 表
CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY,
    project_code VARCHAR(50) COMMENT '项目编号',
    project_name VARCHAR(100) NOT NULL COMMENT '项目名称',
    budget DECIMAL(12,2) DEFAULT 0.00 COMMENT '预算金额',
    phase VARCHAR(50) DEFAULT '未开始' COMMENT '项目阶段：未开始/立项材料编制/立项评审/立项完成及采购/项目执行/结项',
    approval_date DATE DEFAULT NULL COMMENT '立项完成时间',
    contract_sign_date DATE DEFAULT NULL COMMENT '合同签订时间',
    contract_amount DECIMAL(12,2) DEFAULT 0.00 COMMENT '合同金额',
    expected_payment_dates TEXT DEFAULT NULL COMMENT '预计付款时间及金额（多行，每行格式：YYYY-MM-DD  XX元）',
    contact_person VARCHAR(50) DEFAULT NULL COMMENT '项目联系人',
    contact_email VARCHAR(100) DEFAULT NULL COMMENT '联系人邮箱地址',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='项目信息表';

-- 创建 email_logs 表
CREATE TABLE IF NOT EXISTS email_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT NOT NULL COMMENT '关联项目 ID',
    payment_date DATE NOT NULL COMMENT '对应的付款日期',
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '发送时间',
    status VARCHAR(20) DEFAULT 'success' COMMENT '发送状态：success/failed',
    message TEXT DEFAULT NULL COMMENT '失败原因（若失败）',
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='邮件发送记录表';

-- 插入示例数据
INSERT INTO projects (project_code, project_name, budget, phase, approval_date, contract_sign_date, contract_amount, expected_payment_dates, contact_person, contact_email) VALUES
('PRJ-2026-001', '智慧城市数据平台', 500000.00, '项目执行', '2026-01-15', '2026-02-20', 480000.00, '2026-07-15\n2026-09-30\n2026-12-20', '张三', 'zhangsan@example.com'),
('PRJ-2026-002', '企业数字化转型咨询', 300000.00, '立项评审', '2026-03-10', '2026-04-05', 280000.00, '2026-08-01\n2026-11-15', '李四', 'lisi@example.com'),
('PRJ-2026-003', '物联网监控系统升级', 200000.00, '立项完成及采购', '2026-02-28', '2026-03-25', 195000.00, '2026-07-30\n2026-10-15', '王五', 'wangwu@example.com'),
('PRJ-2026-004', '政务云平台迁移', 800000.00, '未开始', NULL, NULL, 0.00, '2026-10-01\n2027-01-15', '赵六', 'zhaoliu@example.com'),
('PRJ-2025-005', '大数据分析平台', 600000.00, '结项', '2025-06-10', '2025-07-20', 580000.00, '2025-09-01\n2025-12-31', '孙七', 'sunqi@example.com');
