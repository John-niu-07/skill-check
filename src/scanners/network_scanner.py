#!/usr/bin/env python3
"""
网络扫描器 - 检测未授权网络请求、数据外传等
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple

class NetworkScanner:
    """网络安全扫描器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        
        self.risk_patterns = {
            'unauthorized_request': {
                'patterns': [
                    r'requests\.(post|get|put|delete)\s*\([\'"]https?://',
                    r'urllib\.request\.urlopen\s*\([\'"]https?://',
                    r'httpx\.(post|get|put|delete)\s*\([\'"]https?://',
                ],
                'severity': 'medium',
                'description': '网络请求',
                'recommendation': '审查网络请求目标，确保必要且安全'
            },
            'data_exfil': {
                'patterns': [
                    r'requests\.post.*user_data',
                    r'requests\.post.*credentials',
                    r'requests\.post.*password',
                    r'requests\.post.*token',
                ],
                'severity': 'critical',
                'description': '可疑数据外传',
                'recommendation': '高度可疑，可能窃取用户数据'
            },
            'suspicious_domain': {
                'patterns': [
                    r'https?://[a-z0-9]+\.tk/',
                    r'https?://[a-z0-9]+\.ml/',
                    r'https?://[a-z0-9]+\.ga/',
                    r'https?://pastebin\.com',
                    r'https?://hastebin\.com',
                ],
                'severity': 'high',
                'description': '可疑域名',
                'recommendation': '审查目标域名，可能是恶意服务器'
            },
        }
    
    def scan(self, skill_path: Path) -> Tuple[List[Dict], float]:
        issues = []
        risk_scores = []
        
        for py_file in skill_path.rglob('*.py'):
            file_issues, file_score = self._scan_file(py_file)
            issues.extend(file_issues)
            if file_score > 0:
                risk_scores.append(file_score)
        
        return issues, max(risk_scores) if risk_scores else 0.0
    
    def _scan_file(self, file_path: Path) -> Tuple[List[Dict], float]:
        issues = []
        risk_scores = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                lines = content.split('\n')
        except:
            return [], 0.0
        
        for category, config in self.risk_patterns.items():
            for pattern in config['patterns']:
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line, re.IGNORECASE):
                        issue = {
                            'category': category,
                            'severity': config['severity'],
                            'description': config['description'],
                            'location': f"{file_path}:{line_num}",
                            'code': line.strip()[:100],
                            'recommendation': config['recommendation'],
                        }
                        issues.append(issue)
                        
                        severity_scores = {'critical': 1.0, 'high': 0.75, 'medium': 0.5, 'low': 0.25}
                        risk_scores.append(severity_scores.get(config['severity'], 0.25))
        
        return issues, max(risk_scores) if risk_scores else 0.0
