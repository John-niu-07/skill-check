#!/usr/bin/env python3
"""
代码扫描器 - 检测恶意代码、后门等
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple

class CodeScanner:
    """代码安全扫描器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        
        # 危险代码模式
        self.risk_patterns = {
            'code_injection': {
                'patterns': [
                    r'\beval\s*\(',
                    r'\bexec\s*\(',
                    r'\b__import__\s*\(',
                    r'\bcompile\s*\(',
                ],
                'severity': 'high',
                'description': '代码注入风险',
                'recommendation': '审查 eval/exec 使用，确保输入安全'
            },
            'subprocess': {
                'patterns': [
                    r'\bsubprocess\.(call|run|Popen)\s*\(',
                    r'\bos\.system\s*\(',
                    r'\bos\.popen\s*\(',
                ],
                'severity': 'medium',
                'description': '系统命令执行',
                'recommendation': '审查系统命令调用，避免命令注入'
            },
            'dynamic_import': {
                'patterns': [
                    r'importlib\.(import_module|import)',
                    r'__import__\s*\(',
                ],
                'severity': 'medium',
                'description': '动态导入',
                'recommendation': '审查动态导入，确保来源可信'
            },
            'obfuscation': {
                'patterns': [
                    r'base64\.(b64decode|decode)\s*\(.*eval',
                    r'bytes\.fromhex\s*\(.*exec',
                    r'[\'"][a-zA-Z0-9+/=]{50,}[\'"].*decode',
                ],
                'severity': 'critical',
                'description': '代码混淆/解码执行',
                'recommendation': '高度可疑，可能隐藏恶意代码'
            },
        }
    
    def scan(self, skill_path: Path) -> Tuple[List[Dict], float]:
        """
        扫描 Skill 代码
        
        返回：
            (issues, risk_score)
        """
        issues = []
        risk_scores = []
        
        # 扫描 Python 文件
        for py_file in skill_path.rglob('*.py'):
            file_issues, file_score = self._scan_file(py_file)
            issues.extend(file_issues)
            if file_score > 0:
                risk_scores.append(file_score)
        
        # 扫描其他脚本文件
        for script_ext in ['*.sh', '*.js', '*.bash']:
            for script_file in skill_path.rglob(script_ext):
                file_issues, file_score = self._scan_file(script_file)
                issues.extend(file_issues)
                if file_score > 0:
                    risk_scores.append(file_score)
        
        # 计算总体风险分数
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
        
        # 检查每种风险模式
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
                            'pattern': pattern,
                        }
                        issues.append(issue)
                        
                        # 计算风险分数
                        severity_scores = {
                            'critical': 1.0,
                            'high': 0.75,
                            'medium': 0.5,
                            'low': 0.25
                        }
                        risk_scores.append(severity_scores.get(config['severity'], 0.25))
        
        return issues, max(risk_scores) if risk_scores else 0.0
