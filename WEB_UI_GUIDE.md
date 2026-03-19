# 🌐 Skill-Check Web UI 使用指南

---

## 🚀 启动 Web 服务

```bash
cd ~/.openclaw/workspace/Skill-Check

# 启动 Web 服务器（默认端口 8768）
python3 src/web_server.py

# 或自定义端口
python3 src/web_server.py --port 9000
```

启动后访问：**http://127.0.0.1:8768**

---

## 📱 页面功能

### 1️⃣ 首页 (`/`)

**功能：**
- 项目介绍
- 核心功能展示
- 扫描统计（总扫描次数、拦截 Skill、严重问题）
- 快速操作按钮

**统计信息：**
- 📊 总扫描次数
- 🚫 拦截 Skill 数量
- 🔴 严重问题数量

---

### 2️⃣ 扫描页面 (`/scan`)

**功能：**
- 从 ClawHub 已安装 Skill 列表中选择
- 或手动输入自定义 Skill 路径
- 实时扫描进度显示
- 扫描结果可视化展示

**使用步骤：**
1. 打开 `/scan` 页面
2. 从下拉列表选择 Skill，或输入路径
3. 点击"🚀 开始扫描"
4. 等待扫描完成
5. 查看详细结果

**扫描结果包括：**
- 风险分数（0.0-1.0）
- 风险等级（Low/Medium/High/Critical）
- 是否允许（✅/❌）
- 问题分类统计
- 详细问题列表（位置、代码、建议）

---

### 3️⃣ 报告页面 (`/reports`)

**功能：**
- 查看所有历史扫描报告
- 按状态过滤（全部/已拦截/已允许）
- 查看报告详情
- 支持点击查看详情

**报告信息：**
- Skill 名称
- 扫描时间
- 风险等级
- 风险分数
- 是否允许
- 问题统计

**报告详情：**
- 完整扫描摘要
- 所有问题列表
- 每个问题的详细信息
  - 类别
  - 严重程度
  - 位置
  - 代码片段
  - 修复建议

---

## 🔌 API 接口

### 获取 Skills 列表
```bash
curl http://127.0.0.1:8768/api/skills
```

**响应：**
```json
{
  "skills": [
    {
      "name": "skill-name",
      "path": "/path/to/skill",
      "has_skill_md": true,
      "description": "...",
      "version": "1.0.0"
    }
  ]
}
```

---

### 执行扫描
```bash
curl -X POST http://127.0.0.1:8768/api/scan \
  -H "Content-Type: application/json" \
  -d '{"path": "/path/to/skill"}'
```

**响应：**
```json
{
  "success": true,
  "result": {
    "skill_name": "...",
    "overall_risk_score": 0.75,
    "risk_level": "high",
    "allowed": false,
    "issues": [...],
    "summary": {...}
  },
  "report_path": "/path/to/report.json"
}
```

---

### 获取报告列表
```bash
curl http://127.0.0.1:8768/api/reports
```

**响应：**
```json
{
  "reports": [
    {
      "id": "skill-name_20260319_010900",
      "skill_name": "...",
      "scan_time": "2026-03-19T01:09:00",
      "risk_level": "critical",
      "overall_risk_score": 1.0,
      "allowed": false
    }
  ]
}
```

---

### 获取单个报告
```bash
curl "http://127.0.0.1:8768/api/report?id=skill-name_20260319_010900"
```

---

## 🎨 UI 特性

### 响应式设计
- ✅ 支持桌面端
- ✅ 支持移动端
- ✅ 自适应布局

### 颜色方案
- 🟢 Low: 绿色 (#28a745)
- 🟡 Medium: 黄色 (#ffc107)
- 🟠 High: 橙色 (#fd7e14)
- 🔴 Critical: 红色 (#dc3545)

### 交互效果
- 卡片悬停动画
- 按钮悬停效果
- 进度条动画
- 平滑滚动

---

## 📊 扫描示例

### 扫描恶意 Skill

1. 打开 `/scan` 页面
2. 选择 `test-malicious-skill`
3. 点击"开始扫描"
4. 查看结果：
   - 风险分数：1.0
   - 风险等级：CRITICAL
   - 是否允许：❌
   - 发现问题：21 个
     - 🔴 Critical: 7
     - 🟠 High: 8
     - 🟡 Medium: 5
     - 🟢 Low: 1

---

## 🔧 自定义配置

### 修改端口
```bash
python3 src/web_server.py --port 9000
```

### 修改 Workspace 目录
```bash
python3 src/web_server.py --workspace /path/to/skills
```

### 修改报告目录
编辑 `src/web_server.py`：
```python
CONFIG = {
    "reports_dir": "/path/to/reports",
    ...
}
```

---

## 🐛 故障排除

### Web 服务无法启动

**检查端口是否被占用：**
```bash
lsof -i :8768
```

**更换端口：**
```bash
python3 src/web_server.py --port 9000
```

### Skills 列表为空

**检查 Workspace 目录：**
```bash
ls ~/.openclaw/workspace/skills
```

**确认目录中有 SKILL.md 文件**

### 扫描失败

**查看日志：**
```bash
tail -f ~/.openclaw/workspace/Skill-Check/logs/skill_check.log
```

**检查 Skill 路径是否正确**

---

## 🎯 最佳实践

1. **安装前扫描** - 从 ClawHub 安装新 Skill 前先扫描
2. **定期审计** - 定期扫描已安装的 Skill
3. **查看报告** - 保存和审查所有扫描报告
4. **更新规则** - 根据新威胁更新检测规则
5. **集成 CI/CD** - 在开发流程中集成自动扫描

---

## 📝 注意事项

- Web 服务默认只在本地运行（127.0.0.1）
- 扫描大型 Skill 可能需要较长时间
- 报告文件会占用磁盘空间，定期清理
- 建议在生产环境前添加认证机制

---

## 🚀 未来计划

- [ ] 用户认证系统
- [ ] 批量扫描功能
- [ ] 报告导出（PDF/HTML）
- [ ] 实时通知
- [ ] 规则管理界面
- [ ] 扫描计划任务
- [ ] API 密钥管理

---

**🎉 享受安全的 Skill 安装体验！** 🛡️
