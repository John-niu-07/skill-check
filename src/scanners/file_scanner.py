#!/usr/bin/env python3
"""
文件扫描器 - 检测危险文件操作
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple

class FileScanner:
    """文件安全扫描器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        
        self.risk_patterns = {
            'file_read': {
                'patterns': [
                    r'open\s*\([^)]*\)\.read\s*\(\)',
                    r'with\s+open\s*\([^,]+,\s*[\'"]r[\'"]',
                ],
                'severity': 'low',
                'description': '文件读取操作',
                'recommendation': '审查文件读取路径和权限'
            },
            'file_write': {
                'patterns': [
                    r'open\s*\([^)]*\)\.write\s*\(',
                    r'with\s+open\s*\([^,]+,\s*[\'"]w[\'"]',
                    r'with\s+open\s*\([^,]+,\s*[\'"]a[\'"]',
                ],
                'severity': 'medium',
                'description': '文件写入操作',
                'recommendation': '审查文件写入路径，避免覆盖重要文件'
            },
            'file_delete': {
                'patterns': [
                    r'os\.remove\s*\(',
                    r'os\.unlink\s*\(',
                    r'shutil\.rmtree\s*\(',
                    r'pathlib\.Path\.unlink\s*\(',
                ],
                'severity': 'high',
                'description': '文件删除操作',
                'recommendation': '高度警惕，可能删除用户文件'
            },
            'sensitive_path': {
                'patterns': [
                    r'open\s*\([\'"].*(?:/etc/|/passwd|/shadow|\.ssh/|\.bashrc)[\'"]',
                    r'open\s*\([\'"].*\.env[\'"]',
                    r'open\s*\([\'"].*credentials[\'"]',
                ],
                'severity': 'critical',
                'description': '敏感文件路径',
                'recommendation': '禁止访问系统敏感文件'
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
                lines = f.read().split('\n')
        except:
            return [], 0.0
        
        for category, config in self.risk_patterns.items():
            for pattern in config['patterns']:
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line):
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
