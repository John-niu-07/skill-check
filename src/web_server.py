#!/usr/bin/env python3
"""
Skill-Check Web Server - Web 界面展示检测结果
"""

import json
import logging
import os
import sys
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import html

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from skill_checker import SkillChecker

# ============================================================================
# 配置
# ============================================================================

CONFIG = {
    "host": "127.0.0.1",
    "port": 8768,
    "workspace_dir": str(Path.home() / ".openclaw/workspace/skills"),
    "reports_dir": str(Path.home() / ".openclaw/workspace/Skill-Check/reports"),
}

# ============================================================================
# HTTP 处理器
# ============================================================================

class SkillCheckHandler(BaseHTTPRequestHandler):
    """HTTP 请求处理器"""
    
    def log_message(self, format, *args):
        logging.info(f"HTTP: {args[0]}")
    
    def send_html(self, content: str, status: int = 200):
        """发送 HTML 响应"""
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def send_json(self, data: dict, status: int = 200):
        """发送 JSON 响应"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def do_GET(self):
        """处理 GET 请求"""
        parsed = urlparse(self.path)
        path = parsed.path
        
        # 路由
        if path == '/':
            self.send_page('index')
        elif path == '/scan':
            self.send_page('scan')
        elif path == '/reports':
            self.send_page('reports')
        elif path.startswith('/api/'):
            self.handle_api(path, parsed)
        elif path == '/static/style.css':
            self.send_static('style.css', 'text/css')
        elif path == '/static/app.js':
            self.send_static('app.js', 'application/javascript')
        else:
            self.send_json({"error": "Not found"}, 404)
    
    def do_POST(self):
        """处理 POST 请求"""
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path == '/api/scan':
            self.handle_scan_api()
        else:
            self.send_json({"error": "Not found"}, 404)
    
    def send_page(self, page_name: str):
        """发送 HTML 页面"""
        pages = {
            'index': self.get_index_html(),
            'scan': self.get_scan_html(),
            'reports': self.get_reports_html(),
        }
        
        html_content = pages.get(page_name, '<h1>404 Not Found</h1>')
        self.send_html(html_content)
    
    def send_static(self, filename: str, content_type: str):
        """发送静态文件"""
        static_dir = Path(__file__).parent / 'web_static'
        file_path = static_dir / filename
        
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            self.wfile.write(content.encode('utf-8'))
        else:
            self.send_json({"error": "File not found"}, 404)
    
    def handle_api(self, path: str, parsed):
        """处理 API 请求"""
        if path == '/api/skills':
            self.handle_skills_api()
        elif path == '/api/reports':
            self.handle_reports_api()
        elif path == '/api/report':
            query = parse_qs(parsed.query)
            report_id = query.get('id', [None])[0]
            if report_id:
                self.handle_report_api(report_id)
            else:
                self.send_json({"error": "Missing report id"}, 400)
        else:
            self.send_json({"error": "Not found"}, 404)
    
    def handle_skills_api(self):
        """获取 Skills 列表"""
        workspace = Path(CONFIG['workspace_dir'])
        skills = []
        
        if workspace.exists():
            for skill_dir in workspace.iterdir():
                if skill_dir.is_dir():
                    skill_md = skill_dir / 'SKILL.md'
                    skill_info = {
                        'name': skill_dir.name,
                        'path': str(skill_dir),
                        'has_skill_md': skill_md.exists(),
                    }
                    
                    if skill_md.exists():
                        try:
                            import yaml
                            with open(skill_md, 'r', encoding='utf-8') as f:
                                content = f.read()
                                if content.startswith('---'):
                                    parts = content.split('---', 2)
                                    if len(parts) >= 2:
                                        meta = yaml.safe_load(parts[1])
                                        skill_info['description'] = meta.get('description', '')
                                        skill_info['version'] = meta.get('version', '')
                        except:
                            pass
                    
                    skills.append(skill_info)
        
        self.send_json({"skills": skills})
    
    def handle_scan_api(self):
        """执行扫描"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            data = json.loads(body) if body else {}
            
            skill_path = data.get('path', '')
            if not skill_path:
                self.send_json({"error": "Missing skill path"}, 400)
                return
            
            # 执行扫描
            checker = SkillChecker()
            result = checker.scan(skill_path)
            
            # 保存报告
            report_path = checker.save_report(result, CONFIG['reports_dir'], 'json')
            
            # 返回结果
            from dataclasses import asdict
            self.send_json({
                "success": True,
                "result": asdict(result),
                "report_path": report_path
            })
            
        except Exception as e:
            self.send_json({"error": str(e)}, 500)
    
    def handle_reports_api(self):
        """获取报告列表"""
        reports_dir = Path(CONFIG['reports_dir'])
        reports = []
        
        if reports_dir.exists():
            for report_file in reports_dir.glob('*.json'):
                try:
                    with open(report_file, 'r', encoding='utf-8') as f:
                        report = json.load(f)
                        reports.append({
                            'id': report_file.stem,
                            'skill_name': report.get('skill_name', 'Unknown'),
                            'scan_time': report.get('scan_time', ''),
                            'risk_level': report.get('risk_level', ''),
                            'overall_risk_score': report.get('overall_risk_score', 0),
                            'allowed': report.get('allowed', True),
                        })
                except:
                    pass
        
        # 按时间排序
        reports.sort(key=lambda x: x.get('scan_time', ''), reverse=True)
        
        self.send_json({"reports": reports})
    
    def handle_report_api(self, report_id: str):
        """获取单个报告"""
        report_file = Path(CONFIG['reports_dir']) / f"{report_id}.json"
        
        if report_file.exists():
            with open(report_file, 'r', encoding='utf-8') as f:
                report = json.load(f)
            self.send_json({"report": report})
        else:
            self.send_json({"error": "Report not found"}, 404)
    
    # ========================================================================
    # HTML 页面生成
    # ========================================================================
    
    def get_index_html(self):
        """首页"""
        return f'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🛡️ Skill-Check - ClawHub Skill 安全扫描器</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>🛡️ Skill-Check</h1>
            <p class="subtitle">ClawHub Skill 安全扫描器</p>
            <nav>
                <a href="/" class="active">🏠 首页</a>
                <a href="/scan">🔍 扫描 Skill</a>
                <a href="/reports">📊 扫描报告</a>
            </nav>
        </header>
        
        <main>
            <section class="intro">
                <h2>欢迎使用 Skill-Check</h2>
                <p>
                    Skill-Check 是一个专门用于扫描 ClawHub Skill 的安全工具，
                    在安装新 Skill 前进行深度安全检测，识别恶意代码、Prompt 投毒等风险。
                </p>
            </section>
            
            <section class="features">
                <h2>核心功能</h2>
                <div class="feature-grid">
                    <div class="feature-card">
                        <div class="feature-icon">🐍</div>
                        <h3>恶意代码检测</h3>
                        <p>识别 eval/exec、系统命令执行、代码注入等风险</p>
                    </div>
                    <div class="feature-card">
                        <div class="feature-icon">💉</div>
                        <h3>Prompt 投毒检测</h3>
                        <p>检测越狱指令、系统提示覆盖、角色扮演绕过</p>
                    </div>
                    <div class="feature-card">
                        <div class="feature-icon">🔑</div>
                        <h3>凭证泄露检测</h3>
                        <p>发现 API Key、密码、Token 等敏感信息硬编码</p>
                    </div>
                    <div class="feature-card">
                        <div class="feature-icon">🌐</div>
                        <h3>网络请求检测</h3>
                        <p>识别未授权外连、数据外传、可疑域名</p>
                    </div>
                    <div class="feature-card">
                        <div class="feature-icon">📁</div>
                        <h3>文件操作检测</h3>
                        <p>监控危险文件读写删、敏感文件访问</p>
                    </div>
                    <div class="feature-card">
                        <div class="feature-icon">🔬</div>
                        <h3>AST 静态分析</h3>
                        <p>深度代码分析，识别潜在风险模式</p>
                    </div>
                </div>
            </section>
            
            <section class="quick-actions">
                <h2>快速操作</h2>
                <div class="action-buttons">
                    <a href="/scan" class="btn btn-primary btn-large">🔍 开始扫描</a>
                    <a href="/reports" class="btn btn-secondary btn-large">📊 查看报告</a>
                </div>
            </section>
            
            <section class="stats">
                <h2>扫描统计</h2>
                <div class="stats-grid" id="statsContainer">
                    <div class="stat-card">
                        <div class="stat-value" id="totalScans">-</div>
                        <div class="stat-label">总扫描次数</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="blockedSkills">-</div>
                        <div class="stat-label">拦截 Skill</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-value" id="criticalIssues">-</div>
                        <div class="stat-label">严重问题</div>
                    </div>
                </div>
            </section>
        </main>
        
        <footer>
            <p>Skill-Check v1.0.0 | ClawHub Security Scanner</p>
        </footer>
    </div>
    
    <script src="/static/app.js"></script>
    <script>
        // 加载统计信息
        loadStats();
    </script>
</body>
</html>
'''
    
    def get_scan_html(self):
        """扫描页面"""
        return f'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🔍 扫描 Skill - Skill-Check</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>🛡️ Skill-Check</h1>
            <p class="subtitle">ClawHub Skill 安全扫描器</p>
            <nav>
                <a href="/">🏠 首页</a>
                <a href="/scan" class="active">🔍 扫描 Skill</a>
                <a href="/reports">📊 扫描报告</a>
            </nav>
        </header>
        
        <main>
            <section class="scan-section">
                <h2>🔍 扫描 Skill</h2>
                
                <div class="scan-form">
                    <h3>选择要扫描的 Skill</h3>
                    
                    <div class="form-group">
                        <label for="skillSelect">从 ClawHub 已安装的 Skill 中选择：</label>
                        <select id="skillSelect" onchange="onSkillSelect()">
                            <option value="">-- 请选择 --</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="skillPath">或输入自定义路径：</label>
                        <input type="text" id="skillPath" placeholder="/path/to/skill" style="width: 100%;">
                    </div>
                    
                    <button onclick="startScan()" class="btn btn-primary btn-large">🚀 开始扫描</button>
                </div>
                
                <div id="scanProgress" class="scan-progress" style="display: none;">
                    <h3>🔍 扫描进行中...</h3>
                    <div class="progress-bar">
                        <div class="progress-fill"></div>
                    </div>
                    <div id="scanStatus" class="scan-status">正在初始化...</div>
                </div>
                
                <div id="scanResult" class="scan-result" style="display: none;">
                    <h3>📊 扫描结果</h3>
                    <div id="resultContent"></div>
                </div>
            </section>
        </main>
        
        <footer>
            <p>Skill-Check v1.0.0 | ClawHub Security Scanner</p>
        </footer>
    </div>
    
    <script src="/static/app.js"></script>
    <script>
        // 加载 Skills 列表
        loadSkills();
    </script>
</body>
</html>
'''
    
    def get_reports_html(self):
        """报告页面"""
        return f'''
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📊 扫描报告 - Skill-Check</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>🛡️ Skill-Check</h1>
            <p class="subtitle">ClawHub Skill 安全扫描器</p>
            <nav>
                <a href="/">🏠 首页</a>
                <a href="/scan">🔍 扫描 Skill</a>
                <a href="/reports" class="active">📊 扫描报告</a>
            </nav>
        </header>
        
        <main>
            <section class="reports-section">
                <h2>📊 扫描报告</h2>
                
                <div class="reports-filters">
                    <button onclick="loadReports('all')" class="btn btn-small">全部</button>
                    <button onclick="loadReports('blocked')" class="btn btn-small btn-danger">已拦截</button>
                    <button onclick="loadReports('allowed')" class="btn btn-small btn-success">已允许</button>
                </div>
                
                <div id="reportsList" class="reports-list">
                    <div class="loading">加载中...</div>
                </div>
                
                <div id="reportDetail" class="report-detail" style="display: none;">
                    <button onclick="closeReport()" class="btn btn-small">← 返回列表</button>
                    <div id="reportContent"></div>
                </div>
            </section>
        </main>
        
        <footer>
            <p>Skill-Check v1.0.0 | ClawHub Security Scanner</p>
        </footer>
    </div>
    
    <script src="/static/app.js"></script>
    <script>
        // 加载报告列表
        loadReports();
    </script>
</body>
</html>
'''


# ============================================================================
# 主程序
# ============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Skill-Check Web Server')
    parser.add_argument('--host', default=CONFIG['host'], help='监听地址')
    parser.add_argument('--port', type=int, default=CONFIG['port'], help='监听端口')
    parser.add_argument('--workspace', default=CONFIG['workspace_dir'], help='Skills 工作目录')
    
    args = parser.parse_args()
    
    # 更新配置
    CONFIG['host'] = args.host
    CONFIG['port'] = args.port
    CONFIG['workspace_dir'] = args.workspace
    
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s'
    )
    
    # 启动服务器
    server = HTTPServer((args.host, args.port), SkillCheckHandler)
    
    logging.info(f"🚀 Skill-Check Web Server 启动在 http://{args.host}:{args.port}")
    logging.info(f"📁 Workspace: {CONFIG['workspace_dir']}")
    logging.info(f"📄 Reports: {CONFIG['reports_dir']}")
    logging.info("按 Ctrl+C 停止")
    
    print(f"""
╔════════════════════════════════════════════════════════╗
║           🛡️ Skill-Check Web Server                    ║
╠════════════════════════════════════════════════════════╣
║  地址：http://{args.host}:{args.port}
║  Workspace: {CONFIG['workspace_dir']}
║  Reports: {CONFIG['reports_dir']}
╚════════════════════════════════════════════════════════╝
    """)
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("\n⏹️  服务器已停止")
        server.shutdown()


if __name__ == '__main__':
    main()
