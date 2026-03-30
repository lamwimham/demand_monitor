"""
钉钉通知模块 - Webhook 推送
"""
import requests
from typing import List, Dict
from loguru import logger
import yaml
from pathlib import Path
from datetime import datetime


class DingTalkNotifier:
    """钉钉 Webhook 通知器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        notifier_config = self.config.get('notifiers', {}).get('dingtalk', {})
        self.webhook = notifier_config.get('webhook')
        self.enabled = notifier_config.get('enabled', False)
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        config_file = Path(config_path)
        if not config_file.exists():
            return {'notifiers': {'dingtalk': {'enabled': False}}}
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def send(self, signal: Dict) -> bool:
        """
        发送单个信号通知
        
        Args:
            signal: 信号字典
        
        Returns:
            是否发送成功
        """
        if not self.enabled or not self.webhook:
            logger.warning("DingTalk notifier is disabled or webhook not configured")
            return False
        
        try:
            # 构建消息
            message = self._build_message(signal)
            
            # 发送请求
            response = requests.post(
                self.webhook,
                json=message,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            result = response.json()
            
            if result.get('errcode') == 0:
                logger.info(f"Notification sent for signal: {signal.get('title', '')[:50]}")
                return True
            else:
                logger.error(f"DingTalk API error: {result}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
            return False
    
    def send_batch(self, signals: List[Dict]) -> int:
        """
        批量发送信号通知
        
        Args:
            signals: 信号列表
        
        Returns:
            成功发送的数量
        """
        if not signals:
            return 0
        
        success_count = 0
        
        # 分组发送（每组最多 10 个，避免消息太长）
        batch_size = 10
        for i in range(0, len(signals), batch_size):
            batch = signals[i:i + batch_size]
            
            try:
                message = self._build_batch_message(batch)
                
                response = requests.post(
                    self.webhook,
                    json=message,
                    headers={'Content-Type': 'application/json'},
                    timeout=10
                )
                
                result = response.json()
                
                if result.get('errcode') == 0:
                    success_count += len(batch)
                    logger.info(f"Batch notification sent: {len(batch)} signals")
                else:
                    logger.error(f"DingTalk API error: {result}")
                    
            except Exception as e:
                logger.error(f"Failed to send batch notification: {e}")
        
        return success_count
    
    def _build_message(self, signal: Dict) -> Dict:
        """构建单个信号的消息"""
        score = signal.get('signal_score', 0)
        
        # 根据分数确定颜色
        if score >= 90:
            color = "#FF0000"  # 红色 - 优秀
            score_emoji = "🔥"
        elif score >= 70:
            color = "#FFA500"  # 橙色 - 良好
            score_emoji = "⭐"
        else:
            color = "#008000"  # 绿色 - 一般
            score_emoji = "📊"
        
        # 构建 Markdown 消息
        content = f"""## {score_emoji} 新需求信号

**分数**: {score:.1f}
**分类**: {signal.get('category', '其他')}
**来源**: {signal.get('source', 'unknown')}

**标题**: {signal.get('title', '')}

**关键词**: {', '.join(signal.get('keywords', [])[:5])}

[查看详情]({signal.get('url', '#')})

---
_生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_"
"""
        
        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"新需求信号 - {signal.get('category', '其他')}",
                "text": content
            }
        }
    
    def _build_batch_message(self, signals: List[Dict]) -> Dict:
        """构建批量信号的消息"""
        # 按分数排序
        signals = sorted(signals, key=lambda x: x.get('signal_score', 0), reverse=True)
        
        # 构建消息头
        content = f"""## 📊 需求信号日报

共发现 **{len(signals)}** 条高价值信号

"""
        
        # 添加每个信号
        for i, signal in enumerate(signals[:10], 1):  # 最多显示 10 个
            score = signal.get('signal_score', 0)
            if score >= 90:
                emoji = "🔥"
            elif score >= 70:
                emoji = "⭐"
            else:
                emoji = "📊"
            
            content += f"""**{i}. {emoji} [{signal.get('category', '其他')}]** {signal.get('title', '')[:50]}
   分数：{score:.1f} | 来源：{signal.get('source', 'unknown')}
   [查看]({signal.get('url', '#')})

"""
        
        if len(signals) > 10:
            content += f"\n... 还有 {len(signals) - 10} 条信号，请登录 Dashboard 查看\n"
        
        content += f"\n---\n_生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_"
        
        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"需求信号日报 - {len(signals)}条",
                "text": content
            }
        }
    
    def send_test(self) -> bool:
        """发送测试消息"""
        test_signal = {
            'title': '测试消息 - 需求监控系统已启动',
            'category': '系统',
            'source': 'system',
            'signal_score': 100,
            'keywords': ['test', 'system'],
            'url': '#'
        }
        
        return self.send(test_signal)
