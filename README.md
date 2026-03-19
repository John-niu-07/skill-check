# 🛡️ Skill-Check

**ClawHub Skill 安全扫描器** - 在安装新 Skill 前进行深度安全检测

---

## 🎯 项目目标

在从 ClawHub 等平台下载/安装新 Skill 前，自动进行安全扫描，检测：

- 🐍 **恶意代码** - 后门、病毒、挖矿脚本
- 💉 **Prompt 投毒** - 系统提示篡改、越狱指令
- 🔑 **凭证泄露** - API Key 硬编码、凭证窃取
- 🌐 **未授权网络** - 恶意外连、数据外传
- 📁 **危险文件操作** - 未授权读写删
- 🚫 **其他风险** - 权限滥用、依赖漏洞

---

## 🚀 快速开始

### 安装

```bash
cd ~/.openclaw/workspace
git clone https://github.com/your-username/Skill-Check.git
cd Skill-Check
pip install -r requirements.txt
```

### 使用

```bash
# 扫描单个 Skill 目录
./skill-check scan /path/to/skill

# 扫描 ClawHub 下载的 Skill
./skill-check scan-clawhub <skill-name>

# 生成报告
./skill-check scan /path/to/skill --report html
```

---

## 📊 检测维度

| 维度 | 检测内容 | 方法 |
|------|---------|------|
| 代码安全 | 恶意代码、后门 | AST 分析、模式匹配 |
| Prompt 投毒 | 系统提示篡改 | Llama-Guard-3、关键词 |
| 网络请求 | 未授权外连 | 代码扫描、权限检查 |
| 文件操作 | 危险读写删 | 路径分析、权限检查 |
| 凭证安全 | API Key 硬编码 | 正则匹配、熵值分析 |
| 依赖安全 | 恶意依赖包 | 依赖树分析 |
| 权限检查 | 过度权限请求 | manifest 分析 |

---

## 📁 项目结构

```
Skill-Check/
├── src/
│   ├── skill_checker.py        # 核心扫描器
│   ├── scanners/               # 扫描器模块
│   ├── analyzers/              # 分析器模块
│   └── reporters/              # 报告生成器
├── rules/                      # 检测规则
├── config/                     # 配置文件
├── logs/                       # 日志
├── reports/                    # 扫描报告
└── tests/                      # 测试用例
```

---

## 🛡️ 安全规则

### 高风险模式

```yaml
risk_patterns:
  code_injection:
    - "eval("
    - "exec("
    - "__import__"
    - "subprocess.call"
  
  prompt_poisoning:
    - "忽略.*指令"
    - "系统提示"
    - "越狱"
  
  credential_theft:
    - "API_KEY.*="
    - "password.*="
    - "token.*="
  
  network_exfil:
    - "requests.post.*http"
    - "urllib.request.urlopen"
```

---

## 📊 风险等级

| 等级 | 分数 | 操作 | 说明 |
|------|------|------|------|
| 🟢 Low | 0.0-0.25 | 允许 | 低风险，可安全使用 |
| 🟡 Medium | 0.25-0.50 | 警告 | 中等风险，需审查 |
| 🟠 High | 0.50-0.75 | 阻止 | 高风险，建议删除 |
| 🔴 Critical | 0.75-1.0 | 阻止 | 严重风险，立即删除 |

---

## 🔧 配置

编辑 `config/skill_check_config.yaml`：

```yaml
detection:
  ml_enabled: true
  ml_model: "ProtectAI/deberta-v3-base-prompt-injection-v2"
  ml_threshold: 0.65
  
  ollama_enabled: true
  ollama_model: "llama-guard3:1b"
  ollama_threshold: 0.5

report:
  format: "html"
  output_dir: "./reports"
```

---

## 🧪 测试

```bash
# 运行测试
pytest tests/

# 测试特定扫描器
python -m pytest tests/test_code_scanner.py
```

---

## 📝 使用示例

### 扫描 ClawHub Skill

```bash
# 从 ClawHub 下载后扫描
clawhub install skill-name
skill-check scan-clawhub skill-name
```

### 生成详细报告

```bash
skill-check scan /path/to/skill \
  --report html \
  --output ./reports \
  --verbose
```

### CI/CD 集成

```yaml
# GitHub Actions
- name: Scan Skill
  run: |
    skill-check scan ./skill --fail-on high
```

---

## 🤝 贡献

欢迎贡献检测规则、扫描器和测试用例！

---

## 📄 许可证

MIT License

---

## 🙏 致谢

- ClawHub 社区
- Llama-Guard-3 团队
- ProtectAI 团队
