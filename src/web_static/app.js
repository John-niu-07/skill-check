// Skill-Check Web UI JavaScript

const API_BASE = window.location.origin;

// ============================================================================
// 首页功能
// ============================================================================

async function loadStats() {
    try {
        const response = await fetch(`${API_BASE}/api/reports`);
        const data = await response.json();
        
        const reports = data.reports || [];
        
        // 更新统计
        document.getElementById('totalScans').textContent = reports.length;
        document.getElementById('blockedSkills').textContent = 
            reports.filter(r => !r.allowed).length;
        document.getElementById('criticalIssues').textContent = 
            reports.reduce((sum, r) => sum + (r.summary?.critical_issues || 0), 0);
    } catch (error) {
        console.error('加载统计失败:', error);
    }
}

// ============================================================================
// 扫描页面功能
// ============================================================================

async function loadSkills() {
    try {
        const response = await fetch(`${API_BASE}/api/skills`);
        const data = await response.json();
        
        const skillSelect = document.getElementById('skillSelect');
        if (!skillSelect) return;
        
        skillSelect.innerHTML = '<option value="">-- 请选择 --</option>';
        
        (data.skills || []).forEach(skill => {
            const option = document.createElement('option');
            option.value = skill.path;
            option.textContent = `${skill.name}${skill.description ? ' - ' + skill.description : ''}`;
            skillSelect.appendChild(option);
        });
    } catch (error) {
        console.error('加载 Skills 失败:', error);
    }
}

function onSkillSelect() {
    const skillSelect = document.getElementById('skillSelect');
    const skillPath = document.getElementById('skillPath');
    
    if (skillSelect && skillSelect.value) {
        skillPath.value = skillSelect.value;
    }
}

async function startScan() {
    const skillPath = document.getElementById('skillPath').value;
    
    if (!skillPath) {
        alert('请选择或输入 Skill 路径');
        return;
    }
    
    // 显示进度
    document.getElementById('scanProgress').style.display = 'block';
    document.getElementById('scanResult').style.display = 'none';
    document.getElementById('scanStatus').textContent = '正在扫描...';
    
    try {
        const response = await fetch(`${API_BASE}/api/scan`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: skillPath })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showResult(data.result);
        } else {
            alert('扫描失败：' + (data.error || '未知错误'));
        }
    } catch (error) {
        alert('扫描失败：' + error.message);
    } finally {
        document.getElementById('scanProgress').style.display = 'none';
    }
}

function showResult(result) {
    const resultContent = document.getElementById('resultContent');
    const scanResult = document.getElementById('scanResult');
    
    if (!resultContent || !scanResult) return;
    
    // 风险等级颜色
    const riskColors = {
        'critical': '#dc3545',
        'high': '#fd7e14',
        'medium': '#ffc107',
        'low': '#28a745'
    };
    
    const riskColor = riskColors[result.risk_level] || '#666';
    
    // 生成 HTML
    let html = `
        <div class="result-summary">
            <div class="result-card">
                <div class="result-value" style="color: ${riskColor}">${result.overall_risk_score}</div>
                <div class="result-label">风险分数</div>
            </div>
            <div class="result-card">
                <div class="result-value ${'risk-' + result.risk_level}">${result.risk_level.toUpperCase()}</div>
                <div class="result-label">风险等级</div>
            </div>
            <div class="result-card">
                <div class="result-value">${result.allowed ? '✅' : '❌'}</div>
                <div class="result-label">是否允许</div>
            </div>
            <div class="result-card">
                <div class="result-value">${result.summary?.total_issues || 0}</div>
                <div class="result-label">发现问题</div>
            </div>
        </div>
        
        <h3>问题详情</h3>
        <div class="issues-list">
    `;
    
    // 问题列表
    (result.issues || []).forEach((issue, index) => {
        const severityClass = 'severity-' + (issue.severity || 'low');
        const issueClass = 'issue-' + (issue.severity || 'low');
        
        html += `
            <div class="issue-item ${issueClass}">
                <div class="issue-header">
                    <span class="issue-category">${issue.category || 'Unknown'}</span>
                    <span class="issue-severity ${severityClass}">${issue.severity || 'low'}</span>
                </div>
                <div class="issue-location">${issue.location || 'N/A'}</div>
                ${issue.code ? `<div class="issue-code">${escapeHtml(issue.code)}</div>` : ''}
                <div class="issue-recommendation">💡 ${issue.recommendation || 'N/A'}</div>
            </div>
        `;
    });
    
    html += `</div>`;
    
    resultContent.innerHTML = html;
    scanResult.style.display = 'block';
    
    // 滚动到结果
    scanResult.scrollIntoView({ behavior: 'smooth' });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============================================================================
// 报告页面功能
// ============================================================================

let currentFilter = 'all';

async function loadReports(filter = 'all') {
    currentFilter = filter;
    
    try {
        const response = await fetch(`${API_BASE}/api/reports`);
        const data = await response.json();
        
        const reportsList = document.getElementById('reportsList');
        if (!reportsList) return;
        
        let reports = data.reports || [];
        
        // 过滤
        if (filter === 'blocked') {
            reports = reports.filter(r => !r.allowed);
        } else if (filter === 'allowed') {
            reports = reports.filter(r => r.allowed);
        }
        
        if (reports.length === 0) {
            reportsList.innerHTML = '<div class="loading">暂无报告</div>';
            return;
        }
        
        // 生成列表
        let html = '';
        reports.forEach(report => {
            const allowedClass = report.allowed ? 'btn-success' : 'btn-danger';
            const allowedText = report.allowed ? '✅ 允许' : '❌ 拦截';
            
            html += `
                <div class="report-item" onclick="viewReport('${report.id}')">
                    <div class="report-header">
                        <span class="report-name">${escapeHtml(report.skill_name)}</span>
                        <span class="report-time">${formatTime(report.scan_time)}</span>
                    </div>
                    <div class="report-summary">
                        <span>风险等级：<span class="risk-${report.risk_level}">${report.risk_level}</span></span>
                        <span>风险分数：${report.overall_risk_score}</span>
                        <span class="btn btn-small ${allowedClass}">${allowedText}</span>
                    </div>
                </div>
            `;
        });
        
        reportsList.innerHTML = html;
    } catch (error) {
        console.error('加载报告失败:', error);
    }
}

async function viewReport(reportId) {
    try {
        const response = await fetch(`${API_BASE}/api/report?id=${reportId}`);
        const data = await response.json();
        
        if (data.report) {
            showReportDetail(data.report);
        }
    } catch (error) {
        console.error('加载报告详情失败:', error);
    }
}

function showReportDetail(report) {
    const reportsList = document.getElementById('reportsList');
    const reportDetail = document.getElementById('reportDetail');
    const reportContent = document.getElementById('reportContent');
    
    if (!reportsList || !reportDetail || !reportContent) return;
    
    const riskColors = {
        'critical': '#dc3545',
        'high': '#fd7e14',
        'medium': '#ffc107',
        'low': '#28a745'
    };
    
    const riskColor = riskColors[report.risk_level] || '#666';
    
    let html = `
        <h2>📊 扫描报告：${escapeHtml(report.skill_name)}</h2>
        
        <div class="result-summary">
            <div class="result-card">
                <div class="result-value" style="color: ${riskColor}">${report.overall_risk_score}</div>
                <div class="result-label">风险分数</div>
            </div>
            <div class="result-card">
                <div class="result-value ${'risk-' + report.risk_level}">${report.risk_level.toUpperCase()}</div>
                <div class="result-label">风险等级</div>
            </div>
            <div class="result-card">
                <div class="result-value">${report.allowed ? '✅' : '❌'}</div>
                <div class="result-label">是否允许</div>
            </div>
            <div class="result-card">
                <div class="result-value">${report.scan_time ? formatTime(report.scan_time) : 'N/A'}</div>
                <div class="result-label">扫描时间</div>
            </div>
        </div>
        
        <h3>扫描摘要</h3>
        <div class="result-summary">
            <div class="result-card">
                <div class="result-value">${report.summary?.total_issues || 0}</div>
                <div class="result-label">总问题数</div>
            </div>
            <div class="result-card">
                <div class="result-value risk-critical">${report.summary?.critical_issues || 0}</div>
                <div class="result-label">Critical</div>
            </div>
            <div class="result-card">
                <div class="result-value risk-high">${report.summary?.high_issues || 0}</div>
                <div class="result-label">High</div>
            </div>
            <div class="result-card">
                <div class="result-value risk-medium">${report.summary?.medium_issues || 0}</div>
                <div class="result-label">Medium</div>
            </div>
            <div class="result-card">
                <div class="result-value risk-low">${report.summary?.low_issues || 0}</div>
                <div class="result-label">Low</div>
            </div>
        </div>
        
        <h3>问题详情</h3>
        <div class="issues-list">
    `;
    
    (report.issues || []).forEach((issue, index) => {
        const severityClass = 'severity-' + (issue.severity || 'low');
        const issueClass = 'issue-' + (issue.severity || 'low');
        
        html += `
            <div class="issue-item ${issueClass}">
                <div class="issue-header">
                    <span class="issue-category">${issue.category || 'Unknown'}</span>
                    <span class="issue-severity ${severityClass}">${issue.severity || 'low'}</span>
                </div>
                <div class="issue-location">${issue.location || 'N/A'}</div>
                ${issue.code ? `<div class="issue-code">${escapeHtml(issue.code)}</div>` : ''}
                <div class="issue-recommendation">💡 ${issue.recommendation || 'N/A'}</div>
            </div>
        `;
    });
    
    html += `</div>`;
    
    reportContent.innerHTML = html;
    reportsList.style.display = 'none';
    reportDetail.style.display = 'block';
}

function closeReport() {
    const reportsList = document.getElementById('reportsList');
    const reportDetail = document.getElementById('reportDetail');
    
    if (reportsList && reportDetail) {
        reportsList.style.display = 'grid';
        reportDetail.style.display = 'none';
    }
}

// ============================================================================
// 工具函数
// ============================================================================

function formatTime(isoString) {
    if (!isoString) return 'N/A';
    const date = new Date(isoString);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 页面加载时自动执行
document.addEventListener('DOMContentLoaded', () => {
    // 根据页面加载相应功能
    if (window.location.pathname === '/') {
        loadStats();
    } else if (window.location.pathname === '/scan') {
        loadSkills();
    } else if (window.location.pathname === '/reports') {
        loadReports();
    }
});
