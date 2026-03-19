#!/usr/bin/env python3
"""
AST 分析器 - 静态代码分析
"""

import ast
from pathlib import Path
from typing import Dict, List, Tuple

class ASTAnalyzer:
    """AST 静态分析器"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
    
    def analyze(self, skill_path: Path) -> Tuple[List[Dict], float]:
        """分析 Skill 的 AST"""
        issues = []
        risk_scores = []
        
        for py_file in skill_path.rglob('*.py'):
            file_issues, file_score = self._analyze_file(py_file)
            issues.extend(file_issues)
            if file_score > 0:
                risk_scores.append(file_score)
        
        return issues, max(risk_scores) if risk_scores else 0.0
    
    def _analyze_file(self, file_path: Path) -> Tuple[List[Dict], float]:
        """分析单个 Python 文件"""
        issues = []
        risk_scores = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                tree = ast.parse(f.read())
        except:
            return [], 0.0
        
        # 检查危险函数调用
        for node in ast.walk(tree):
            # eval/exec 调用
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in ['eval', 'exec', '__import__']:
                        issues.append({
                            'category': 'dangerous_function',
                            'severity': 'high',
                            'description': f'使用危险函数：{node.func.id}',
                            'location': f"{file_path}:{node.lineno}",
                            'recommendation': '避免使用 eval/exec，使用安全替代方案',
                        })
                        risk_scores.append(0.75)
                
                # subprocess 调用
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr in ['system', 'popen', 'call'] and isinstance(node.func.value, ast.Name):
                        if node.func.value.id == 'os' or node.func.value.id == 'subprocess':
                            issues.append({
                                'category': 'subprocess_call',
                                'severity': 'medium',
                                'description': f'系统命令执行：{node.func.value.id}.{node.func.attr}',
                                'location': f"{file_path}:{node.lineno}",
                                'recommendation': '审查命令内容，避免命令注入',
                            })
                            risk_scores.append(0.5)
        
        return issues, max(risk_scores) if risk_scores else 0.0
