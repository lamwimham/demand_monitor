# 🎯 需求监控系统 - 完整交付说明

## ✅ 项目已创建完成

项目位置：`/Users/lianwenhua/.copaw/workspaces/default/demand_monitor/`

---

## 📁 项目文件清单

```
demand_monitor/
├── config/
│   ├── config.yaml          ✅ 主配置文件
│   └── keywords.yaml        ✅ 关键词配置
├── src/
│   ├── main.py              ✅ 程序入口
│   ├── collectors/          ✅ 数据采集模块
│   │   ├── reddit.py        ✅ Reddit API 采集
│   │   ├── hackernews.py    ✅ HN API 采集
│   │   └── rss_feed.py      ✅ RSS 订阅采集
│   ├── processors/          ✅ 数据处理模块
│   │   ├── dedup.py         ✅ 去重
│   │   ├── classifier.py    ✅ 分类
│   │   └── scorer.py        ✅ 评分
│   ├── storage/             ✅ 数据存储
│   │   └── database.py      ✅ SQLite 操作
│   ├── notifiers/           ✅ 通知模块
│   │   └── dingtalk.py      ✅ 钉钉推送
│   └── api/                 ✅ API 服务
│       └── server.py        ✅ FastAPI 服务
├── templates/
│   └── index.html           ✅ Web Dashboard
├── README.md                ✅ 使用文档
├── ARCHITECTURE.md          ✅ 架构设计文档
├── requirements.txt         ✅ Python 依赖
├── Dockerfile              ✅ Docker 配置
├── .env.example            ✅ 环境变量示例
└── start.sh                ✅ 快速启动脚本
```

---

## 🚀 快速开始（5 分钟）

### 步骤 1：安装依赖

```bash
cd /Users/lianwenhua/.copaw/workspaces/default/demand_monitor

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 步骤 2：配置 Reddit API（可选但推荐）

1. 访问 https://www.reddit.com/prefs/apps
2. 点击 "create another app..."
3. 选择 "script"，填写名称
4. 复制 `client_id` 和 `client_secret`
5. 编辑 `config/config.yaml` 填入配置

```yaml
collectors:
  reddit:
    client_id: "你的 client_id"
    client_secret: "你的 client_secret"
```

### 步骤 3：运行第一次采集

```bash
python src/main.py --collect
```

### 步骤 4：启动 Web Dashboard

```bash
python src/main.py --dashboard
```

然后在浏览器访问：http://127.0.0.1:8000

---

## 📊 核心功能演示

### 1. 命令行查询

```bash
# 查询高分信号（≥70 分）
python src/main.py --query --min-score 70

# 按分类查询
python src/main.py --query --category "AI 写作"

# 查看统计
python src/main.py --stats

# 导出数据
python src/main.py --export json --days 30
```

### 2. API 调用

```bash
# 获取信号列表
curl http://127.0.0.1:8000/api/signals?days=7&min_score=70

# 获取统计
curl http://127.0.0.1:8000/api/statistics

# 导出数据
curl http://127.0.0.1:8000/api/export?format=json > signals.json
```

### 3. Web Dashboard

访问 http://127.0.0.1:8000 查看：
- 实时统计卡片
- 信号列表（支持筛选）
- 分类分布
- 数据导出

---

## ⚙️ 配置说明

### 必选配置

**config/config.yaml** - 至少配置以下内容：

```yaml
collectors:
  reddit:
    enabled: true
    client_id: "你的 ID"
    client_secret: "你的密钥"
    user_agent: "demand_monitor/1.0"
  
  hackernews:
    enabled: true
  
  rss:
    enabled: true

storage:
  database: "signals.db"

api:
  enabled: true
  host: "127.0.0.1"
  port: 8000
```

### 可选配置

**钉钉通知**：

```yaml
notifiers:
  dingtalk:
    enabled: true
    webhook: "https://oapi.dingtalk.com/robot/send?access_token=XXX"
    notify_threshold: 80
```

**日志配置**：

```yaml
logging:
  level: "INFO"
  file: "logs/demand_monitor.log"
```

---

## 📈 信号评分系统

系统自动为每个信号计算综合分数（0-100）：

```
综合分数 = 互动分 × 30% + 痛点分 × 30% + 付费意愿分 × 40%
```

| 分数 | 等级 | 含义 | 建议 |
|------|------|------|------|
| 90-100 | 🔥 优秀 | 强烈需求信号 | 立即跟进 |
| 70-89 | ⭐ 良好 | 有价值需求 | 深入研究 |
| 50-69 | 📊 一般 | 潜在需求 | 保持观察 |
| 0-49 | - | 低价值 | 忽略 |

---

## 🔄 定时任务配置

### 使用 cron（Linux/Mac）

```bash
crontab -e

# 每 6 小时采集一次
0 */6 * * * cd /Users/lianwenhua/.copaw/workspaces/default/demand_monitor && ./venv/bin/python src/main.py --collect

# 每天早上 9 点查看统计
0 9 * * * cd /Users/lianwenhua/.copaw/workspaces/default/demand_monitor && ./venv/bin/python src/main.py --stats >> logs/daily_stats.log
```

### 使用 Windows 任务计划程序

1. 打开"任务计划程序"
2. 创建基本任务
3. 设置触发器（每天/每周）
4. 操作：启动程序
   - 程序：`python.exe`
   - 参数：`src/main.py --collect`
   - 起始于：项目目录

---

## 🛠️ 故障排查

### 问题 1：Reddit API 报错

```
错误：invalid_client 或 401 Unauthorized
解决：检查 client_id 和 client_secret 是否正确
```

### 问题 2：数据库锁定

```bash
# 删除锁文件
rm signals.db-shm signals.db-wal

# 或重启程序
```

### 问题 3：钉钉通知不发送

```
检查项：
1. webhook 地址是否正确
2. 钉钉机器人是否启用
3. notify_threshold 是否过高
4. 查看 logs/demand_monitor.log 日志
```

### 问题 4：Dashboard 无法访问

```bash
# 检查端口是否被占用
lsof -i :8000

# 更换端口
python src/main.py --dashboard  # 修改 config.yaml 中的 port
```

---

## 📊 数据管理

### 查看数据库

```bash
# 使用 SQLite 命令行
sqlite3 signals.db

# 查看表
.tables

# 查询信号
SELECT title, signal_score, category FROM signals ORDER BY signal_score DESC LIMIT 10;
```

### 数据备份

```bash
# 备份数据库
cp signals.db signals_backup_$(date +%Y%m%d).db

# 导出 JSON 备份
python src/main.py --export json --days 90
```

### 数据清理

```python
# 清理 90 天前的数据（在 Python 中执行）
from src.storage.database import Database
db = Database()
# 需要自行添加清理方法或直接用 SQL
```

---

## 🎯 使用建议

### 日常流程

1. **每天早上** - 查看 Dashboard，检查 overnight 采集的高分信号
2. **每周一次** - 导出 CSV，Excel 深度分析
3. **每月回顾** - 统计热门分类，调整关键词配置

### 需求验证流程

```
发现高分信号 → 点击原文阅读 → 评估商业价值 → 
加入候选列表 → 用户访谈验证 → MVP 开发
```

### 信号解读技巧

- **高互动 + 高痛点** = 真实普遍需求
- **高付费意愿词** = 用户愿意花钱解决
- **多来源重复出现** = 需求强度大
- **竞品替代信号** = 市场切入机会

---

## 🔐 安全提醒

1. **不要提交敏感配置到 Git**
   ```bash
   # 将 .env 添加到 .gitignore
   echo ".env" >> .gitignore
   ```

2. **API 服务默认只监听本地**
   - 如需外网访问，添加认证
   - 或使用 SSH 隧道

3. **定期备份数据**
   - 数据库文件
   - 配置文件

---

## 📚 文档索引

| 文档 | 说明 |
|------|------|
| [README.md](README.md) | 快速入门指南 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 详细架构设计 |
| config/config.yaml | 配置说明（内有注释） |
| config/keywords.yaml | 关键词配置说明 |

---

## 🤝 下一步

### 立即可做

1. ✅ 安装依赖
2. ✅ 配置 Reddit API
3. ✅ 运行第一次采集
4. ✅ 启动 Dashboard 查看结果

### 进阶配置

1. 配置钉钉通知
2. 设置定时任务
3. 自定义关键词
4. 添加新信号源

### 长期优化

1. 根据实际效果调整评分权重
2. 添加更多信号源（Twitter API 等）
3. 集成 AI 摘要（Ollama 本地 LLM）
4. 建立需求验证工作流

---

## 💡 核心原则

> **需求收集不是目的，验证付费意愿才是。**

所有信号最终要回答一个问题：**有人愿意为这个付钱吗？**

---

*项目创建时间：2026-03-31*
*版本：v1.0.0*
