"""
数据存储模块 - SQLite 数据库操作
"""
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any
import json
from loguru import logger


class Database:
    """SQLite 数据库操作类"""
    
    def __init__(self, db_path: str = "signals.db"):
        self.db_path = Path(db_path)
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表结构"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            
            # 信号表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    source TEXT NOT NULL,
                    source_id TEXT UNIQUE,
                    url TEXT,
                    author TEXT,
                    category TEXT,
                    signal_score REAL DEFAULT 0,
                    engagement_score REAL DEFAULT 0,
                    pain_score REAL DEFAULT 0,
                    payment_intent_score REAL DEFAULT 0,
                    keywords TEXT,
                    is_processed INTEGER DEFAULT 0,
                    is_notified INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 原始数据表（存储原始帖子/评论）
            conn.execute("""
                CREATE TABLE IF NOT EXISTS raw_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    signal_id INTEGER,
                    platform TEXT NOT NULL,
                    post_id TEXT NOT NULL,
                    post_data TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (signal_id) REFERENCES signals(id)
                )
            """)
            
            # 分类表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 数据源配置表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    type TEXT NOT NULL,
                    enabled INTEGER DEFAULT 1,
                    config TEXT,
                    last_run TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # 运行日志表
            conn.execute("""
                CREATE TABLE IF NOT EXISTS run_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    collector TEXT NOT NULL,
                    status TEXT NOT NULL,
                    records_fetched INTEGER DEFAULT 0,
                    records_processed INTEGER DEFAULT 0,
                    error_message TEXT,
                    started_at TIMESTAMP,
                    completed_at TIMESTAMP
                )
            """)
            
            # 创建索引
            conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_source ON signals(source)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_category ON signals(category)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_score ON signals(signal_score)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_signals_created ON signals(created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_raw_posts_platform ON raw_posts(platform)")
            
            # 插入默认分类
            default_categories = [
                'AI 写作', 'AI 图像', 'AI 视频', 'AI 语音',
                '生产力工具', 'SaaS', '营销工具', '数据分析', '其他'
            ]
            for cat in default_categories:
                conn.execute(
                    "INSERT OR IGNORE INTO categories (name) VALUES (?)",
                    (cat,)
                )
            
            conn.commit()
        logger.info(f"Database initialized: {self.db_path}")
    
    def insert_signal(self, signal: Dict[str, Any]) -> Optional[int]:
        """插入或更新信号"""
        with sqlite3.connect(self.db_path) as conn:
            try:
                cursor = conn.execute("""
                    INSERT INTO signals 
                    (title, content, source, source_id, url, author, category,
                     signal_score, engagement_score, pain_score, payment_intent_score,
                     keywords, is_processed, is_notified)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_id) DO UPDATE SET
                    title = excluded.title,
                    content = excluded.content,
                    signal_score = excluded.signal_score,
                    engagement_score = excluded.engagement_score,
                    pain_score = excluded.pain_score,
                    payment_intent_score = excluded.payment_intent_score,
                    category = excluded.category,
                    keywords = excluded.keywords,
                    updated_at = CURRENT_TIMESTAMP
                """, (
                    signal.get('title'),
                    signal.get('content', ''),
                    signal.get('source'),
                    signal.get('source_id'),
                    signal.get('url'),
                    signal.get('author'),
                    signal.get('category'),
                    signal.get('signal_score', 0),
                    signal.get('engagement_score', 0),
                    signal.get('pain_score', 0),
                    signal.get('payment_intent_score', 0),
                    json.dumps(signal.get('keywords', [])),
                    0,
                    0
                ))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError as e:
                logger.warning(f"Duplicate signal: {signal.get('source_id')}")
                return None
    
    def insert_raw_post(self, signal_id: int, platform: str, post_id: str, post_data: Dict):
        """插入原始帖子数据"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO raw_posts (signal_id, platform, post_id, post_data)
                VALUES (?, ?, ?, ?)
            """, (signal_id, platform, post_id, json.dumps(post_data)))
            conn.commit()
    
    def get_unprocessed_signals(self, limit: int = 100) -> List[Dict]:
        """获取未处理的信号"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM signals 
                WHERE is_processed = 0 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_unnotified_high_score_signals(self, threshold: float = 80) -> List[Dict]:
        """获取未通知的高分信号"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM signals 
                WHERE is_notified = 0 
                AND signal_score >= ?
                ORDER BY signal_score DESC
            """, (threshold,))
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_as_processed(self, signal_id: int):
        """标记信号为已处理"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE signals SET is_processed = 1, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (signal_id,))
            conn.commit()
    
    def mark_as_notified(self, signal_id: int):
        """标记信号为已通知"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                UPDATE signals SET is_notified = 1, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (signal_id,))
            conn.commit()
    
    def get_recent_signals(self, days: int = 7, limit: int = 100) -> List[Dict]:
        """获取最近的信号"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM signals 
                WHERE created_at >= datetime('now', ?)
                ORDER BY signal_score DESC, created_at DESC
                LIMIT ?
            """, (f'-{days} days', limit))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_signals_by_category(self, category: str, limit: int = 50) -> List[Dict]:
        """按分类获取信号"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM signals 
                WHERE category = ?
                ORDER BY signal_score DESC, created_at DESC
                LIMIT ?
            """, (category, limit))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_statistics(self, days: int = 7) -> Dict:
        """获取统计数据"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 总信号数
            total = conn.execute("""
                SELECT COUNT(*) FROM signals 
                WHERE created_at >= datetime('now', ?)
            """, (f'-{days} days',)).fetchone()[0]
            
            # 按来源统计
            by_source = conn.execute("""
                SELECT source, COUNT(*) as count 
                FROM signals 
                WHERE created_at >= datetime('now', ?)
                GROUP BY source
            """, (f'-{days} days',)).fetchall()
            
            # 按分类统计
            by_category = conn.execute("""
                SELECT category, COUNT(*) as count 
                FROM signals 
                WHERE created_at >= datetime('now', ?)
                GROUP BY category
            """, (f'-{days} days',)).fetchall()
            
            # 高分信号数
            high_score = conn.execute("""
                SELECT COUNT(*) FROM signals 
                WHERE signal_score >= 80
                AND created_at >= datetime('now', ?)
            """, (f'-{days} days',)).fetchone()[0]
            
            return {
                'total': total,
                'high_score': high_score,
                'by_source': {row['source']: row['count'] for row in by_source},
                'by_category': {row['category']: row['count'] for row in by_category}
            }
    
    def log_run(self, collector: str, status: str, records_fetched: int = 0,
                records_processed: int = 0, error_message: str = None):
        """记录运行日志"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO run_logs 
                (collector, status, records_fetched, records_processed, error_message, started_at, completed_at)
                VALUES (?, ?, ?, ?, ?, datetime('now'), datetime('now'))
            """, (collector, status, records_fetched, records_processed, error_message))
            conn.commit()
    
    def export_to_json(self, days: int = 30) -> List[Dict]:
        """导出数据为 JSON"""
        signals = self.get_recent_signals(days=days, limit=10000)
        for signal in signals:
            signal['keywords'] = json.loads(signal['keywords']) if signal['keywords'] else []
        return signals
    
    def export_to_csv(self, filepath: str, days: int = 30):
        """导出数据为 CSV"""
        import csv
        signals = self.get_recent_signals(days=days, limit=10000)
        
        if not signals:
            return
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=signals[0].keys())
            writer.writeheader()
            for signal in signals:
                signal['keywords'] = json.loads(signal['keywords']) if signal['keywords'] else []
                writer.writerow(signal)
