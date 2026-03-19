#!/usr/bin/env python3
"""
凭证扫描器 - 检测 API Key、密码等敏感信息泄露
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple

class SecretScanner:
    """凭证安全扫描器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        
        # 敏感信息模式
        self.secret_patterns = {
            'api_key': {
                'patterns': [
                    r'(?:api[_-]?key|apikey)\s*[=:]\s*[\'"][a-zA-Z0-9_\-]{20,}[\'"]',
                    r'(?:API_KEY|ApiKey)\s*=\s*[\'"][a-zA-Z0-9_\-]{20,}[\'"]',
                    r'sk-[a-zA-Z0-9]{32,}',  # OpenAI key
                    r'ghp_[a-zA-Z0-9]{36}',  # GitHub token
                ],
                'severity': 'critical',
                'description': 'API Key 硬编码',
                'recommendation': '使用环境变量或密钥管理服务'
            },
            'password': {
                'patterns': [
                    r'(?:password|passwd|pwd)\s*[=:]\s*[\'"][^\'"]{4,}[\'"]',
                    r'(?:PASSWORD|PASSWD)\s*=\s*[\'"][^\'"]{4,}[\'"]',
                ],
                'severity': 'high',
                'description': '密码硬编码',
                'recommendation': '使用环境变量或密钥管理服务'
            },
            'token': {
                'patterns': [
                    r'(?:access[_-]?token|auth[_-]?token)\s*[=:]\s*[\'"][a-zA-Z0-9_\-]{20,}[\'"]',
                    r'(?:TOKEN|Bearer)\s+[a-zA-Z0-9_\-]{20,}',
                ],
                'severity': 'high',
                'description': '认证 Token 硬编码',
                'recommendation': '使用环境变量或 OAuth 流程'
            },
            'private_key': {
                'patterns': [
                    r'-----BEGIN\s+(?:RSA\s+)?PRIVATE\s+KEY-----',
                    r'-----BEGIN\s+OPENSSH\s+PRIVATE\s+KEY-----',
                ],
                'severity': 'critical',
                'description': '私钥硬编码',
                'recommendation': '使用密钥管理服务，不要硬编码私钥'
            },
            'database_url': {
                'patterns': [
                    r'(?:mongodb|mysql|postgres|redis)://[^:]+:[^@]+@',
                ],
                'severity': 'high',
                'description': '数据库连接字符串硬编码',
                'recommendation': '使用环境变量存储数据库凭证'
            },
        }
    
    def scan(self, skill_path: Path) -> Tuple[List[Dict], float]:
        """扫描 Skill 的敏感信息"""
        issues = []
        risk_scores = []
        
        # 排除的文件/目录
        exclude_dirs = {'__pycache__', '.git', 'node_modules', 'venv', '.venv'}
        exclude_files = {'package-lock.json', 'yarn.lock', 'poetry.lock'}
        
        # 扫描所有文本文件
        for file_path in skill_path.rglob('*'):
            if file_path.is_file():
                # 跳过排除的目录和文件
                if any(exclude in str(file_path) for exclude in exclude_dirs):
                    continue
                if file_path.name in exclude_files:
                    continue
                
                # 只扫描文本文件
                if file_path.suffix in ['.py', '.js', '.ts', '.json', '.yaml', '.yml', '.md', '.txt', '.sh', '.env', '.toml']:
                    file_issues, file_score = self._scan_file(file_path)
                    issues.extend(file_issues)
                    if file_score > 0:
                        risk_scores.append(file_score)
        
        overall_score = max(risk_scores) if risk_scores else 0.0
        
        return issues, overall_score
    
    def _scan_file(self, file_path: Path) -> Tuple[List[Dict], float]:
        """扫描单个文件"""
        issues = []
        risk_scores = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            return [], 0.0
        
        # 检查每种敏感信息模式
        for category, config in self.secret_patterns.items():
            for pattern in config['patterns']:
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line, re.IGNORECASE):
                        # 脱敏显示
                        masked_code = re.sub(r'[=:]\s*[\'"]?[a-zA-Z0-9_\-]{10,}', '=***REDACTED***', line.strip()[:100])
                        
                        issue = {
                            'category': category,
                            'severity': config['severity'],
                            'description': config['description'],
                            'location': f"{file_path}:{line_num}",
                            'code': masked_code,
                            'recommendation': config['recommendation'],
                            'pattern': pattern,
                        }
                        issues.append(issue)
                        
                        severity_scores = {
                            'critical': 1.0,
                            'high': 0.75,
                            'medium': 0.5,
                            'low': 0.25
                        }
                        risk_scores.append(severity_scores.get(config['severity'], 0.25))
        
        return issues, max(risk_scores) if risk_scores else 0.0
