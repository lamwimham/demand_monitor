"""
需求监控系统 - 主程序入口
"""
import sys
from pathlib import Path
from loguru import logger
from datetime import datetime
import yaml

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.collectors.reddit import RedditCollector
from src.collectors.hackernews import HackerNewsCollector
from src.collectors.rss_feed import RSSCollector
from src.processors.dedup import Deduplicator
from src.processors.classifier import SignalClassifier
from src.processors.scorer import SignalScorer
from src.storage.database import Database
from src.notifiers.dingtalk import DingTalkNotifier


class DemandMonitor:
    """需求监控系统主类"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        
        # 初始化日志
        self._setup_logging()
        
        # 初始化组件
        self.db = Database(self.config.get('storage', {}).get('database', 'signals.db'))
        self.deduplicator = Deduplicator(self.config_path)
        self.classifier = SignalClassifier()
        self.scorer = SignalScorer(self.config_path)
        
        # 初始化采集器
        self.collectors = {
            'reddit': RedditCollector(self.config_path),
            'hackernews': HackerNewsCollector(self.config_path),
            'rss': RSSCollector(self.config_path)
        }
        
        # 初始化通知器
        self.notifier = DingTalkNotifier(self.config_path)
        
        logger.info("Demand Monitor initialized")
    
    def _load_config(self) -> Dict:
        """加载配置文件"""
        config_file = Path(self.config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_file}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _setup_logging(self):
        """配置日志"""
        log_config = self.config.get('logging', {})
        log_level = log_config.get('level', 'INFO')
        log_file = log_config.get('file', 'logs/demand_monitor.log')
        
        # 创建日志目录
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 配置 loguru
        logger.remove()  # 移除默认处理器
        logger.add(
            log_file,
            level=log_level,
            rotation="10 MB",
            retention=5,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} - {message}"
        )
        logger.add(
            sys.stderr,
            level=log_level,
            format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
        )
    
    def run_collection(self):
        """运行数据采集"""
        logger.info("Starting data collection...")
        
        all_signals = []
        
        # 运行各个采集器
        for name, collector in self.collectors.items():
            try:
                logger.info(f"Running collector: {name}")
                signals = collector.collect()
                logger.info(f"Collected {len(signals)} signals from {name}")
                
                # 记录运行日志
                self.db.log_run(
                    collector=name,
                    status='success',
                    records_fetched=len(signals)
                )
                
                all_signals.extend(signals)
                
            except Exception as e:
                logger.error(f"Collector {name} failed: {e}")
                self.db.log_run(
                    collector=name,
                    status='failed',
                    error_message=str(e)
                )
        
        logger.info(f"Total signals collected: {len(all_signals)}")
        
        # 去重
        existing_signals = self.db.get_recent_signals(days=1, limit=1000)
        unique_signals = self.deduplicator.deduplicate(all_signals, existing_signals)
        
        # 分类
        unique_signals = self.classifier.classify_batch(unique_signals)
        
        # 评分
        unique_signals = self.scorer.score_batch(unique_signals)
        
        logger.info(f"After processing: {len(unique_signals)} unique signals")
        
        # 存储到数据库
        stored_count = 0
        for signal in unique_signals:
            signal_id = self.db.insert_signal(signal)
            if signal_id:
                stored_count += 1
        
        logger.info(f"Stored {stored_count} signals to database")
        
        # 发送高分信号通知
        self._send_notifications()
        
        return len(unique_signals)
    
    def _send_notifications(self):
        """发送高分信号通知"""
        notify_config = self.config.get('notifiers', {}).get('dingtalk', {})
        
        if not notify_config.get('enabled', False):
            return
        
        threshold = notify_config.get('notify_threshold', 80)
        
        # 获取未通知的高分信号
        high_score_signals = self.db.get_unnotified_high_score_signals(threshold)
        
        if not high_score_signals:
            return
        
        logger.info(f"Sending notifications for {len(high_score_signals)} high-score signals")
        
        # 发送通知
        self.notifier.send_batch(high_score_signals)
        
        # 标记为已通知
        for signal in high_score_signals:
            self.db.mark_as_notified(signal['id'])
    
    def run_dashboard(self):
        """运行 Web Dashboard"""
        from src.api.server import run_server
        
        api_config = self.config.get('api', {})
        if api_config.get('enabled', True):
            host = api_config.get('host', '127.0.0.1')
            port = api_config.get('port', 8000)
            logger.info(f"Starting API server on {host}:{port}")
            run_server(host, port)
    
    def query(self, category: str = None, min_score: float = 0, limit: int = 50):
        """查询信号"""
        if category:
            signals = self.db.get_signals_by_category(category, limit)
        else:
            signals = self.db.get_recent_signals(days=7, limit=limit)
        
        # 过滤最低分数
        signals = [s for s in signals if s.get('signal_score', 0) >= min_score]
        
        return signals
    
    def export(self, format: str = 'json', days: int = 30, output_path: str = None):
        """导出数据"""
        if format == 'json':
            data = self.db.export_to_json(days)
            import json
            output = output_path or f'export_{datetime.now().strftime("%Y%m%d")}.json'
            with open(output, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Exported {len(data)} signals to {output}")
            return output
        
        elif format == 'csv':
            output = output_path or f'export_{datetime.now().strftime("%Y%m%d")}.csv'
            self.db.export_to_csv(output, days)
            logger.info(f"Exported signals to {output}")
            return output
        
        else:
            raise ValueError(f"Unsupported export format: {format}")
    
    def get_statistics(self, days: int = 7):
        """获取统计数据"""
        return self.db.get_statistics(days)


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Demand Monitor - 需求监控系统')
    parser.add_argument('--config', default='config/config.yaml', help='配置文件路径')
    parser.add_argument('--collect', action='store_true', help='运行数据采集')
    parser.add_argument('--query', action='store_true', help='查询信号')
    parser.add_argument('--category', type=str, help='分类过滤')
    parser.add_argument('--min-score', type=float, default=0, help='最低分数')
    parser.add_argument('--limit', type=int, default=50, help='返回数量限制')
    parser.add_argument('--export', type=str, choices=['json', 'csv'], help='导出数据')
    parser.add_argument('--days', type=int, default=30, help='导出天数')
    parser.add_argument('--stats', action='store_true', help='显示统计')
    parser.add_argument('--dashboard', action='store_true', help='启动 Web Dashboard')
    
    args = parser.parse_args()
    
    # 初始化监控器
    monitor = DemandMonitor(args.config)
    
    if args.collect:
        monitor.run_collection()
    
    if args.query:
        signals = monitor.query(args.category, args.min_score, args.limit)
        for s in signals:
            print(f"[{s.get('signal_score', 0):.1f}] {s.get('category', '其他')} - {s.get('title', '')[:80]}")
    
    if args.export:
        monitor.export(args.export, args.days)
    
    if args.stats:
        stats = monitor.get_statistics()
        print(f"\n=== 统计数据 (最近 7 天) ===")
        print(f"总信号数：{stats['total']}")
        print(f"高分信号：{stats['high_score']}")
        print(f"\n按来源:")
        for source, count in stats['by_source'].items():
            print(f"  {source}: {count}")
        print(f"\n按分类:")
        for cat, count in stats['by_category'].items():
            print(f"  {cat}: {count}")
    
    if args.dashboard:
        monitor.run_dashboard()
    
    # 如果没有指定任何操作，运行采集
    if not any([args.collect, args.query, args.export, args.stats, args.dashboard]):
        monitor.run_collection()


if __name__ == '__main__':
    main()
