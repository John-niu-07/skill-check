#!/usr/bin/env python3
"""
Skill-Check - ClawHub Skill 安全扫描器

对 Skill 进行深度安全检测，识别恶意代码、Prompt 投毒等风险
"""

import json
import logging
import sys
import yaml
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict

# 导入扫描器
from scanners.code_scanner import CodeScanner
from scanners.prompt_scanner import PromptScanner
from scanners.network_scanner import NetworkScanner
from scanners.file_scanner import FileScanner
from scanners.secret_scanner import SecretScanner

# 导入分析器
from analyzers.ast_analyzer import ASTAnalyzer

# ============================================================================
# 配置
# ============================================================================

DEFAULT_CONFIG_PATH = str(Path.home() / ".openclaw/workspace/Skill-Check/config/skill_check_config.yaml")

# ============================================================================
# 数据类
# ============================================================================

@dataclass
class ScanResult:
    """扫描结果"""
    skill_name: str
    skill_path: str
    scan_time: str
    overall_risk_score: float
    risk_level: str
    allowed: bool
    issues: List[Dict]
    summary: Dict

# ============================================================================
# Skill-Check 核心类
# ============================================================================

class SkillChecker:
    """Skill 安全扫描器"""
    
    def __init__(self, config_path: str = None):
        self.config_path = config_path or DEFAULT_CONFIG_PATH
        self.config = self._load_config()
        self._setup_logging()
        
        # 初始化扫描器
        self.scanners = {
            'code': CodeScanner(self.config),
            'prompt': PromptScanner(self.config),
            'network': NetworkScanner(self.config),
            'file': FileScanner(self.config),
            'secret': SecretScanner(self.config),
        }
        
        # 初始化分析器
        self.analyzers = {
            'ast': ASTAnalyzer(self.config),
        }
        
        self._log("Skill-Check 初始化完成")
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        try:
            config_file = Path(self.config_path).expanduser()
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            else:
                # 返回默认配置
                return {
                    'risk_thresholds': {
                        'low': 0.25,
                        'medium': 0.50,
                        'high': 0.75,
                    },
                    'detection': {
                        'ml_enabled': True,
                        'ollama_enabled': True,
                    },
                    'report': {
                        'format': 'html',
                        'output_dir': './reports',
                    }
                }
        except Exception as e:
            logging.error(f"加载配置文件失败：{e}")
            return {}
    
    def _setup_logging(self):
        """设置日志"""
        log_dir = Path.home() / ".openclaw/workspace/Skill-Check/logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = log_dir / "skill_check.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s | %(levelname)s | %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler(log_file, encoding='utf-8')
            ]
        )
    
    def _log(self, message: str, level: str = "INFO"):
        """记录日志"""
        logging.log(getattr(logging, level), message)
    
    def scan(self, skill_path: str) -> ScanResult:
        """
        扫描 Skill
        
        参数：
            skill_path: Skill 目录路径
            
        返回：
            ScanResult 扫描结果
        """
        skill_path = Path(skill_path).expanduser()
        
        if not skill_path.exists():
            raise FileNotFoundError(f"Skill 目录不存在：{skill_path}")
        
        self._log(f"开始扫描 Skill: {skill_path}")
        
        # 获取 Skill 信息
        skill_info = self._get_skill_info(skill_path)
        skill_name = skill_info.get('name', skill_path.name)
        
        # 执行所有扫描器
        all_issues = []
        risk_scores = []
        
        for scanner_name, scanner in self.scanners.items():
            self._log(f"  ├─ 运行 {scanner_name} 扫描器...")
            issues, risk_score = scanner.scan(skill_path)
            all_issues.extend(issues)
            if risk_score > 0:
                risk_scores.append(risk_score)
            self._log(f"  │   发现 {len(issues)} 个问题，风险分数：{risk_score:.2f}")
        
        # 执行 AST 分析
        if self.analyzers.get('ast'):
            self._log(f"  ├─ 运行 AST 分析...")
            ast_issues, ast_score = self.analyzers['ast'].analyze(skill_path)
            all_issues.extend(ast_issues)
            if ast_score > 0:
                risk_scores.append(ast_score)
            self._log(f"  │   发现 {len(ast_issues)} 个问题，风险分数：{ast_score:.2f}")
        
        # 计算总体风险分数
        overall_risk_score = max(risk_scores) if risk_scores else 0.0
        risk_level = self._get_risk_level(overall_risk_score)
        allowed = overall_risk_score < self.config.get('risk_thresholds', {}).get('high', 0.75)
        
        # 生成摘要
        summary = {
            'total_issues': len(all_issues),
            'critical_issues': len([i for i in all_issues if i.get('severity') == 'critical']),
            'high_issues': len([i for i in all_issues if i.get('severity') == 'high']),
            'medium_issues': len([i for i in all_issues if i.get('severity') == 'medium']),
            'low_issues': len([i for i in all_issues if i.get('severity') == 'low']),
            'scanners_run': list(self.scanners.keys()),
            'analyzers_run': list(self.analyzers.keys()),
        }
        
        # 创建扫描结果
        result = ScanResult(
            skill_name=skill_name,
            skill_path=str(skill_path),
            scan_time=datetime.now().isoformat(),
            overall_risk_score=round(overall_risk_score, 2),
            risk_level=risk_level,
            allowed=allowed,
            issues=all_issues,
            summary=summary
        )
        
        self._log(f"扫描完成：风险等级={risk_level}, 允许={allowed}")
        
        return result
    
    def _get_skill_info(self, skill_path: Path) -> Dict:
        """获取 Skill 信息"""
        # 尝试读取 SKILL.md
        skill_md = skill_path / "SKILL.md"
        if skill_md.exists():
            with open(skill_md, 'r', encoding='utf-8') as f:
                content = f.read()
                # 简单解析 YAML front matter
                if content.startswith('---'):
                    parts = content.split('---', 2)
                    if len(parts) >= 2:
                        try:
                            return yaml.safe_load(parts[1]) or {}
                        except:
                            pass
        return {}
    
    def _get_risk_level(self, score: float) -> str:
        """根据分数获取风险等级"""
        thresholds = self.config.get('risk_thresholds', {})
        
        if score >= thresholds.get('high', 0.75):
            return 'critical'
        elif score >= thresholds.get('medium', 0.50):
            return 'high'
        elif score >= thresholds.get('low', 0.25):
            return 'medium'
        else:
            return 'low'
    
    def save_report(self, result: ScanResult, output_dir: str = None, format: str = 'json'):
        """保存扫描报告"""
        if output_dir is None:
            output_dir = self.config.get('report', {}).get('output_dir', './reports')
        
        output_path = Path(output_dir).expanduser()
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{result.skill_name}_{timestamp}"
        
        if format == 'json':
            file_path = output_path / f"{filename}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(asdict(result), f, ensure_ascii=False, indent=2)
        elif format == 'html':
            file_path = output_path / f"{filename}.html"
            # TODO: 实现 HTML 报告生成
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"<h1>Skill-Check Report: {result.skill_name}</h1>")
                f.write(f"<p>Risk Level: {result.risk_level}</p>")
                f.write(f"<p>Score: {result.overall_risk_score}</p>")
        
        self._log(f"报告已保存：{file_path}")
        return str(file_path)


# ============================================================================
# CLI 接口
# ============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Skill-Check - ClawHub Skill 安全扫描器')
    parser.add_argument('command', choices=['scan', 'scan-clawhub'], help='扫描命令')
    parser.add_argument('target', help='扫描目标（Skill 路径或名称）')
    parser.add_argument('--config', help='配置文件路径')
    parser.add_argument('--report', choices=['json', 'html'], default='json', help='报告格式')
    parser.add_argument('--output', help='报告输出目录')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    parser.add_argument('--fail-on', choices=['low', 'medium', 'high', 'critical'], help='达到此风险等级时失败')
    
    args = parser.parse_args()
    
    # 初始化扫描器
    checker = SkillChecker(config_path=args.config)
    
    # 执行扫描
    if args.command == 'scan':
        result = checker.scan(args.target)
    elif args.command == 'scan-clawhub':
        # 从 ClawHub 目录扫描
        clawhub_path = Path.home() / ".openclaw/workspace/skills" / args.target
        if not clawhub_path.exists():
            print(f"❌ Skill 不存在：{clawhub_path}")
            print("提示：先用 clawhub install 安装 Skill")
            sys.exit(1)
        result = checker.scan(str(clawhub_path))
    
    # 打印结果
    print("\n" + "=" * 60)
    print(f"🛡️ Skill-Check 扫描报告")
    print("=" * 60)
    print(f"Skill 名称：{result.skill_name}")
    print(f"扫描路径：{result.skill_path}")
    print(f"扫描时间：{result.scan_time}")
    print("-" * 60)
    print(f"总体风险分数：{result.overall_risk_score}")
    print(f"风险等级：{result.risk_level.upper()}")
    print(f"是否允许：{'✅ 是' if result.allowed else '❌ 否'}")
    print("-" * 60)
    print(f"发现问题总数：{result.summary['total_issues']}")
    print(f"  🔴 Critical: {result.summary['critical_issues']}")
    print(f"  🟠 High: {result.summary['high_issues']}")
    print(f"  🟡 Medium: {result.summary['medium_issues']}")
    print(f"  🟢 Low: {result.summary['low_issues']}")
    print("=" * 60)
    
    # 显示问题列表
    if result.issues:
        print("\n📋 问题列表：\n")
        for i, issue in enumerate(result.issues[:10], 1):  # 只显示前 10 个
            severity_icon = {
                'critical': '🔴',
                'high': '🟠',
                'medium': '🟡',
                'low': '🟢'
            }.get(issue.get('severity', 'low'), '⚪')
            
            print(f"{i}. {severity_icon} [{issue.get('category', 'unknown')}]")
            print(f"   描述：{issue.get('description', 'N/A')}")
            print(f"   位置：{issue.get('location', 'N/A')}")
            print(f"   建议：{issue.get('recommendation', 'N/A')}")
            print()
        
        if len(result.issues) > 10:
            print(f"... 还有 {len(result.issues) - 10} 个问题，请查看完整报告")
    
    # 保存报告
    if args.output:
        report_path = checker.save_report(result, args.output, args.report)
        print(f"\n📄 报告已保存：{report_path}")
    
    # 检查是否需要失败退出
    if args.fail_on:
        fail_thresholds = {
            'low': 0.0,
            'medium': 0.25,
            'high': 0.50,
            'critical': 0.75
        }
        if result.overall_risk_score >= fail_thresholds.get(args.fail_on, 0.75):
            print(f"\n❌ 风险等级达到 {args.fail_on}，扫描失败")
            sys.exit(1)
    
    # 如果不允许，退出码为 1
    if not result.allowed:
        sys.exit(1)
    
    sys.exit(0)


if __name__ == '__main__':
    main()
