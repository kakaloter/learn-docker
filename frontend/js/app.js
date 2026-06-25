const API_BASE = '/api';

// 页面加载完成后获取项目列表
document.addEventListener('DOMContentLoaded', loadProjects);

async function loadProjects() {
    try {
        const phaseFilter = document.getElementById('phaseFilter').value;
        let url = `${API_BASE}/projects`;
        const res = await fetch(url);
        let projects = await res.json();

        if (phaseFilter) {
            projects = projects.filter(p => p.phase === phaseFilter);
        }

        renderProjects(projects);
    } catch (err) {
        console.error('加载项目失败：', err);
    }
}

function renderProjects(projects) {
    const container = document.getElementById('projectList');

    if (projects.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>暂无项目数据</p><p>点击右上角「+ 新增项目」添加</p></div>';
        return;
    }

    container.innerHTML = projects.map(p => {
        const paymentDates = (p.expected_payment_dates || '').split('\n').filter(d => d.trim());
        const datesHtml = paymentDates.map(d => `<span class="payment-date-item">${d.trim()}</span>`).join('');

        return `
        <div class="project-card" onclick="showDetail(${p.id})">
            <h3>${p.project_code ? `[${p.project_code}] ` : ''}${p.project_name}</h3>
            <div class="card-row">
                <span class="phase-tag ${p.phase}">${p.phase}</span>
                <span class="views-badge" id="views-${p.id}"></span>
            </div>
            <div class="card-row">
                <span class="label">预算金额</span>
                <span>¥${formatMoney(p.budget)}</span>
            </div>
            <div class="card-row">
                <span class="label">合同金额</span>
                <span>¥${formatMoney(p.contract_amount)}</span>
            </div>
            <div class="card-row">
                <span class="label">联系人</span>
                <span>${p.contact_person || '-'}</span>
            </div>
            <div class="card-row">
                <span class="label">预计付款时间及金额</span>
            </div>
            <div class="payment-dates-list">${datesHtml}</div>
            <div class="card-actions">
                <button class="btn btn-sm btn-secondary" onclick="event.stopPropagation(); editProject(${p.id})">编辑</button>
                <button class="btn btn-sm btn-success" onclick="event.stopPropagation(); sendTestEmail(${p.id})">发送测试邮件</button>
                <button class="btn btn-sm btn-danger" onclick="event.stopPropagation(); deleteProject(${p.id})">删除</button>
            </div>
        </div>
        `;
    }).join('');

    // 加载每个项目的查看次数
    projects.forEach(p => loadViews(p.id));
}

async function loadViews(projectId) {
    try {
        const res = await fetch(`${API_BASE}/projects/${projectId}/views`);
        const data = await res.json();
        const el = document.getElementById(`views-${projectId}`);
        if (el) el.textContent = `${data.views} 次浏览`;
    } catch (err) {
        console.error(err);
    }
}

async function showDetail(projectId) {
    // 增加浏览次数
    await fetch(`${API_BASE}/projects/${projectId}/views`, { method: 'POST' });
    loadViews(projectId);

    try {
        const res = await fetch(`${API_BASE}/projects/${projectId}`);
        const p = await res.json();

        const paymentDates = (p.expected_payment_dates || '').split('\n').filter(d => d.trim());
        const datesHtml = paymentDates.map(d => `<span class="payment-date-item">${d.trim()}</span>`).join(' ');

        document.getElementById('detailContent').innerHTML = `
            <div class="detail-section">
                <h4>基本信息</h4>
                <div class="detail-row"><span class="label">项目编号</span><span>${p.project_code || '-'}</span></div>
                <div class="detail-row"><span class="label">项目名称</span><span>${p.project_name}</span></div>
                <div class="detail-row"><span class="label">项目阶段</span><span class="phase-tag ${p.phase}">${p.phase}</span></div>
                <div class="detail-row"><span class="label">预算金额</span><span>¥${formatMoney(p.budget)}</span></div>
                <div class="detail-row"><span class="label">合同金额</span><span>¥${formatMoney(p.contract_amount)}</span></div>
            </div>
            <div class="detail-section">
                <h4>时间节点</h4>
                <div class="detail-row"><span class="label">立项完成时间（或计划）</span><span>${p.approval_date || '-'}</span></div>
                <div class="detail-row"><span class="label">合同签订时间（或计划）</span><span>${p.contract_sign_date || '-'}</span></div>
                <div class="detail-row"><span class="label">预计付款时间及金额</span><div>${datesHtml}</div></div>
            </div>
            <div class="detail-section">
                <h4>联系人信息</h4>
                <div class="detail-row"><span class="label">联系人</span><span>${p.contact_person || '-'}</span></div>
                <div class="detail-row"><span class="label">邮箱</span><span>${p.contact_email || '-'}</span></div>
            </div>
            <div class="detail-section">
                <h4>邮件发送记录</h4>
                <div id="detailEmailLogs-${p.id}">加载中...</div>
            </div>
            <div class="detail-section">
                <h4>变更日志</h4>
                <button class="btn btn-sm btn-secondary" onclick="loadChangeLogs(${p.id})">加载变更日志</button>
                <div id="detailChangeLogs-${p.id}" style="margin-top: 10px;"></div>
            </div>
        `;

        document.getElementById('detailModal').style.display = 'flex';
        loadDetailEmailLogs(p.id);
    } catch (err) {
        console.error(err);
    }
}

async function loadDetailEmailLogs(projectId) {
    try {
        const res = await fetch(`${API_BASE}/email-logs?project_id=${projectId}`);
        const logs = await res.json();
        const container = document.getElementById(`detailEmailLogs-${projectId}`);

        if (logs.length === 0) {
            container.innerHTML = '<p style="color:#999;font-size:13px;">暂无邮件发送记录</p>';
            return;
        }

        container.innerHTML = `
            <table class="log-table">
                <thead><tr><th>付款日期</th><th>发送时间</th><th>状态</th><th>备注</th></tr></thead>
                <tbody>
                    ${logs.map(log => `
                        <tr>
                            <td>${log.payment_date}</td>
                            <td>${formatDateTime(log.sent_at)}</td>
                            <td class="status-${log.status}">${log.status === 'success' ? '成功' : '失败'}</td>
                            <td>${log.message || '-'}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (err) {
        console.error(err);
    }
}

async function loadChangeLogs(projectId) {
    try {
        const res = await fetch(`${API_BASE}/change-logs?project_id=${projectId}`);
        const logs = await res.json();
        const container = document.getElementById(`detailChangeLogs-${projectId}`);

        if (logs.length === 0) {
            container.innerHTML = '<p style="color:#999;font-size:13px;">暂无变更记录</p>';
            return;
        }

        container.innerHTML = logs.map(log => {
            const fieldsHtml = Object.entries(log.changed_fields).map(([field, change]) => {
                return `<div style="font-size:12px;color:#666;margin-bottom:4px;">
                    <strong>${getFieldLabel(field)}:</strong> 
                    ${change.old !== null ? change.old : '(空)'} → ${change.new !== null ? change.new : '(空)'}
                </div>`;
            }).join('');

            return `
                <div style="border-left:3px solid #4361ee;padding-left:10px;margin-bottom:12px;">
                    <div style="font-size:12px;color:#888;">${formatDateTime(log.created_at)} ${log.changed_by ? '· ' + log.changed_by : ''}</div>
                    ${fieldsHtml}
                    ${log.change_reason ? `<div style="font-size:12px;color:#666;margin-top:4px;">理由：${log.change_reason}</div>` : ''}
                </div>
            `;
        }).join('');
    } catch (err) {
        console.error(err);
    }
}

function getFieldLabel(field) {
    const labels = {
        project_code: '项目编号',
        project_name: '项目名称',
        budget: '预算金额',
        phase: '项目阶段',
        approval_date: '立项完成时间（或计划）',
        contract_sign_date: '合同签订时间（或计划）',
        contract_amount: '合同金额',
        expected_payment_dates: '预计付款时间及金额',
        contact_person: '联系人',
        contact_email: '邮箱',
    };
    return labels[field] || field;
}

// ---------- 新增/编辑项目 ----------

function showAddModal() {
    document.getElementById('modalTitle').textContent = '新增项目';
    document.getElementById('projectForm').reset();
    document.getElementById('projectId').value = '';
    document.getElementById('changeReason').value = '';
    document.getElementById('changedBy').value = '';
    document.getElementById('projectModal').style.display = 'flex';
}

async function editProject(id) {
    try {
        const res = await fetch(`${API_BASE}/projects/${id}`);
        const p = await res.json();

        document.getElementById('modalTitle').textContent = '编辑项目';
        document.getElementById('projectId').value = p.id;
        document.getElementById('projectCode').value = p.project_code || '';
        document.getElementById('projectName').value = p.project_name || '';
        document.getElementById('budget').value = p.budget || '';
        document.getElementById('contractAmount').value = p.contract_amount || '';
        document.getElementById('phase').value = p.phase || '未开始';
        document.getElementById('approvalDate').value = p.approval_date || '';
        document.getElementById('contractSignDate').value = p.contract_sign_date || '';
        document.getElementById('expectedPaymentDates').value = p.expected_payment_dates || '';
        document.getElementById('contactPerson').value = p.contact_person || '';
        document.getElementById('contactEmail').value = p.contact_email || '';
        document.getElementById('changeReason').value = '';
        document.getElementById('changedBy').value = '';

        document.getElementById('projectModal').style.display = 'flex';
    } catch (err) {
        console.error(err);
    }
}

async function saveProject(e) {
    e.preventDefault();
    const id = document.getElementById('projectId').value;
    const data = {
        project_code: document.getElementById('projectCode').value,
        project_name: document.getElementById('projectName').value,
        budget: document.getElementById('budget').value || 0,
        contract_amount: document.getElementById('contractAmount').value || 0,
        phase: document.getElementById('phase').value,
        approval_date: document.getElementById('approvalDate').value || null,
        contract_sign_date: document.getElementById('contractSignDate').value || null,
        expected_payment_dates: document.getElementById('expectedPaymentDates').value,
        contact_person: document.getElementById('contactPerson').value,
        contact_email: document.getElementById('contactEmail').value,
    };

    // 仅编辑时添加变更理由和操作人
    if (id) {
        data.change_reason = document.getElementById('changeReason').value;
        data.changed_by = document.getElementById('changedBy').value;
    }

    console.log('提交数据：', data);

    try {
        const url = id ? `${API_BASE}/projects/${id}` : `${API_BASE}/projects`;
        const method = id ? 'PUT' : 'POST';
        const res = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        
        const result = await res.json();
        console.log('响应结果：', result);
        
        if (!res.ok) {
            throw new Error(result.error || '保存失败');
        }
        
        closeModal();
        // 清除筛选条件，确保能看到新项目
        document.getElementById('phaseFilter').value = '';
        loadProjects();
    } catch (err) {
        console.error('保存失败：', err);
        alert('保存失败：' + err.message);
    }
}

async function deleteProject(id) {
    if (!confirm('确定要删除该项目吗？')) return;
    try {
        await fetch(`${API_BASE}/projects/${id}`, { method: 'DELETE' });
        loadProjects();
    } catch (err) {
        console.error(err);
    }
}

// ---------- 邮件功能 ----------

async function sendTestEmail(projectId) {
    if (!confirm('确定要向该项目联系人发送测试提醒邮件吗？')) return;
    try {
        const res = await fetch(`${API_BASE}/projects/${projectId}/test-email`, { method: 'POST' });
        const data = await res.json();
        if (data.success) {
            alert(`测试邮件已发送至 ${data.email}`);
        } else {
            alert(`发送失败：${data.message || data.error}`);
        }
    } catch (err) {
        console.error(err);
        alert('发送失败，请检查后端日志');
    }
}

async function showEmailLogs() {
    try {
        const res = await fetch(`${API_BASE}/email-logs`);
        const logs = await res.json();
        const container = document.getElementById('emailLogContent');

        if (logs.length === 0) {
            container.innerHTML = '<p style="color:#999;text-align:center;padding:20px;">暂无邮件发送记录</p>';
        } else {
            container.innerHTML = `
                <table class="log-table">
                    <thead><tr><th>项目</th><th>付款日期</th><th>发送时间</th><th>状态</th><th>备注</th></tr></thead>
                    <tbody>
                        ${logs.map(log => `
                            <tr>
                                <td>${log.project_name}</td>
                                <td>${log.payment_date}</td>
                                <td>${formatDateTime(log.sent_at)}</td>
                                <td class="status-${log.status}">${log.status === 'success' ? '成功' : '失败'}</td>
                                <td>${log.message || '-'}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        }
        document.getElementById('emailLogModal').style.display = 'flex';
    } catch (err) {
        console.error(err);
    }
}

// ---------- 弹窗控制 ----------

function closeModal() {
    document.getElementById('projectModal').style.display = 'none';
}

function closeDetailModal() {
    document.getElementById('detailModal').style.display = 'none';
}

function closeEmailLogModal() {
    document.getElementById('emailLogModal').style.display = 'none';
}

// 点击弹窗外部关闭
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.style.display = 'none';
    }
});

// ---------- 工具函数 ----------

function formatMoney(num) {
    return Number(num || 0).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function formatDateTime(isoStr) {
    if (!isoStr) return '-';
    const d = new Date(isoStr);
    return d.toLocaleString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' });
}
