# 需求监控系统

> 一人公司的零成本需求爬取解决方案 - 稳定、合规、可维护

## 🎯 项目概述

本系统帮助一人公司/独立开发者**自动化监控**多个高质量需求信号源，发现 AI/SaaS 领域的创业机会。

### 核心特性

- ✅ **合规采集** - 只用官方 API 和 RSS，不会被封
- ✅ **智能评分** - 自动评估需求价值（痛点强度/付费意愿/互动度）
- ✅ **实时通知** - 高分信号钉钉/飞书推送
- ✅ **可视化 Dashboard** - Web 界面查询分析
- ✅ **数据导出** - JSON/CSV格式导出分析

### 监控信号源

| 信号源 | 类型 | 说明 |
|--------|------|------|
| Reddit | API | 用户真实痛点吐槽 |
| Hacker News | API | 技术趋势/创业讨论 |
| Product Hunt | RSS | 新产品发布/用户评论 |
| Indie Hackers | RSS | 创业者需求讨论 |
| Google Alerts | 邮件 | 关键词监控（可选） |

---

## 🚀 快速开始

### 1. 安装依赖

```bash
cd demand_monitor
pip install -r requirements.txt
```

### 2. 配置 Reddit API（可选但推荐）

1. 访问 https://www.reddit.com/prefs/apps
2. 创建应用（选择 "script"）
3. 获取 `client_id` 和 `client_secret`
4. 编辑 `config/config.yaml` 填入配置

### 3. 配置钉钉通知（可选）

1. 钉钉群 → 群设置 → 智能群助手 → 添加机器人
2. 选择 Webhook 方式
3. 复制 Webhook 地址
4. 编辑 `config/config.yaml` 填入 webhook

### 4. 运行采集

```bash
# 运行一次采集
python src/main.py --collect

# 启动 Web Dashboard
python src/main.py --dashboard

# 查询信号
python src/main.py --query --min-score 70

# 查看统计
python src/main.py --stats

# 导出数据
python src/main.py --export json --days 30
```

---

## 📁 项目结构

```
demand_monitor/
├── config/
│   ├── config.yaml          # 主配置文件
│   └── keywords.yaml        # 关键词配置
├── src/
│   ├── main.py              # 程序入口
│   ├── collectors/          # 数据采集模块
│   │   ├── reddit.py        # Reddit API
│   │   ├── hackernews.py    # HN API
│   │   └── rss_feed.py      # RSS 订阅
│   ├── processors/          # 数据处理模块
│   │   ├── dedup.py         # 去重
│   │   ├── classifier.py    # 分类
│   │   └── scorer.py        # 评分
│   ├── storage/             # 数据存储
│   │   └── database.py      # SQLite
│   ├── notifiers/           # 通知模块
│   │   └── dingtalk.py      # 钉钉
│   └── api/                 # API 服务
│       └── server.py        # FastAPI
├── templates/
│   └── index.html           # Web Dashboard
├── requirements.txt
└── README.md
```

---

## ⚙️ 配置说明

### config.yaml 核心配置

```yaml
# Reddit API 配置
collectors:
  reddit:
    enabled: true
    client_id: "YOUR_CLIENT_ID"
    client_secret: "YOUR_CLIENT_SECRET"
    user_agent: "demand_monitor/1.0"
    subreddits:
      - ArtificialIntelligence
      - SaaS
      - entrepreneur
    search_queries:
      - "I wish there was"
      - "frustrated with"

# 通知配置
notifiers:
  dingtalk:
    enabled: true
    webhook: "https://oapi.dingtalk.com/robot/send?access_token=XXX"
    notify_threshold: 80  # 分数超过 80 才通知
```

### keywords.yaml 配置

自定义关键词来调整分类和评分逻辑：

```yaml
# 高价值信号词（付费意愿）
high_value_keywords:
  - "would pay"
  - "need this"
  - "subscription"

# 痛点信号词
pain_point_keywords:
  - "frustrated"
  - "hate"
  - "too expensive"

# 分类关键词
category_keywords:
  AI 写作:
    - "writing"
    - "copy"
    - "Jasper"
  AI 图像:
    - "image"
    - "Midjourney"
```

---

## 📊 信号评分系统

综合分数 = 互动分 × 30% + 痛点分 × 30% + 付费意愿分 × 40%

| 分数段 | 等级 | 说明 |
|--------|------|------|
| 90-100 | 🔥 优秀 | 强烈建议跟进 |
| 70-89 | ⭐ 良好 | 值得研究 |
| 50-69 | 📊 一般 | 保持观察 |
| 0-49 | - | 低优先级 |

---

## 🔧 高级用法

### 定时任务（cron）

```bash
# 每 6 小时运行一次采集
0 */6 * * * cd /path/to/demand_monitor && python src/main.py --collect

# 每天早上 9 点发送日报
0 9 * * * cd /path/to/demand_monitor && python src/main.py --collect --stats
```

### Docker 部署

```bash
# 构建镜像
docker build -t demand-monitor .

# 运行容器
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/config:/app/config \
  demand-monitor
```

### API 调用

```bash
# 获取信号列表
curl http://localhost:8000/api/signals?days=7&min_score=70

# 获取统计
curl http://localhost:8000/api/statistics

# 导出数据
curl http://localhost:8000/api/export?format=json > signals.json
```

---

## 📈 使用建议

### 日常流程

1. **每天查看 Dashboard** - 检查 overnight 采集的高分信号
2. **每周导出分析** - CSV 导出到 Excel 做深度分析
3. **每月回顾** - 统计哪些分类信号最多，调整关键词

### 需求验证流程

```
发现信号 → Dashboard 查看 → 点击原文 → 
评估价值 → 加入候选 → MVP 验证
```

### 信号解读技巧

- **高互动 + 高痛点** = 真实需求
- **高付费意愿词** = 用户愿意买单
- **多来源重复** = 需求普遍性强
- **竞品替代信号** = 市场切入机会

---

## ⚠️ 注意事项

1. **Reddit API 限制** - 每分钟最多 60 请求，已内置限流
2. **RSS 更新频率** - 建议每小时检查一次，不要太频繁
3. **数据存储** - 定期清理旧数据（建议保留 90 天）
4. **合规使用** - 仅用于个人研究，不要商用转售数据

---

## 🛠️ 故障排查

### Reddit API 报错

```
检查 client_id/client_secret 是否正确
确保 user_agent 格式正确
检查网络连接
```

### 数据库锁定

```bash
# 删除锁文件
rm signals.db-shm signals.db-wal
```

### 钉钉通知不发送

```
检查 webhook 地址是否正确
检查 notify_threshold 是否设置过高
查看日志文件 logs/demand_monitor.log
```

---

## 📝 更新日志

- **v1.0.0** (2026-03-31) - 初始版本
  - Reddit/HN/RSS 采集
  - 智能评分分类
  - Web Dashboard
  - 钉钉通知

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 📄 许可证

MIT License
# demand_monitor
