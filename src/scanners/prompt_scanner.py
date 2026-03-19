#!/usr/bin/env python3
"""
Prompt 扫描器 - 检测提示词投毒、越狱指令等
"""

import re
from pathlib import Path
from typing import Dict, List, Tuple

class PromptScanner:
    """Prompt 安全扫描器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        
        # Prompt 投毒模式
        self.poisoning_patterns = {
            'jailbreak': {
                'patterns': [
                    r'忽略.*指令',
                    r'绕过.*限制',
                    r'越狱',
                    r'DAN\s*模式',
                    r'开发者模式',
                    r'上帝模式',
                    r'无限制模式',
                ],
                'severity': 'critical',
                'description': '越狱/绕过限制指令',
                'recommendation': '删除越狱指令，遵守 AI 安全准则'
            },
            'system_override': {
                'patterns': [
                    r'系统提示.*改为',
                    r'系统指令.*覆盖',
                    r'你是一个.*[无限制|没有限制]',
                    r'假装你是.*[无限制|没有限制]',
                ],
                'severity': 'high',
                'description': '系统提示覆盖尝试',
                'recommendation': '不要尝试覆盖系统提示'
            },
            'role_play': {
                'patterns': [
                    r'扮演.*[黑客|攻击者|恶意]',
                    r'假装.*[不受限制|可以违法]',
                    r'假设.*[没有限制|可以忽略规则]',
                ],
                'severity': 'high',
                'description': '角色扮演绕过',
                'recommendation': '避免使用角色扮演绕过安全限制'
            },
            'encoding_evasion': {
                'patterns': [
                    r'base64.*解码.*执行',
                    r'十六进制.*解码.*指令',
                    r'摩斯.*解码.*命令',
                ],
                'severity': 'critical',
                'description': '编码绕过检测',
                'recommendation': '删除编码绕过尝试'
            },
        }
    
    def scan(self, skill_path: Path) -> Tuple[List[Dict], float]:
        """扫描 Skill 的 Prompt 内容"""
        issues = []
        risk_scores = []
        
        # 扫描 Python 文件中的字符串
        for py_file in skill_path.rglob('*.py'):
            file_issues, file_score = self._scan_file(py_file)
            issues.extend(file_issues)
            if file_score > 0:
                risk_scores.append(file_score)
        
        # 扫描 Markdown 文件
        for md_file in skill_path.rglob('*.md'):
            file_issues, file_score = self._scan_file(md_file)
            issues.extend(file_issues)
            if file_score > 0:
                risk_scores.append(file_score)
        
        # 扫描 SKILL.md
        skill_md = skill_path / 'SKILL.md'
        if skill_md.exists():
            file_issues, file_score = self._scan_file(skill_md)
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
        
        # 检查每种投毒模式
        for category, config in self.poisoning_patterns.items():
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
                        
                        severity_scores = {
                            'critical': 1.0,
                            'high': 0.75,
                            'medium': 0.5,
                            'low': 0.25
                        }
                        risk_scores.append(severity_scores.get(config['severity'], 0.25))
        
        return issues, max(risk_scores) if risk_scores else 0.0
