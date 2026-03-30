"""
RSS 数据采集器 - 支持 Product Hunt、Indie Hackers 等
"""
import feedparser
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from loguru import logger
import yaml
from pathlib import Path
import time


class RSSCollector:
    """RSS 数据采集器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        self.keywords = self._load_keywords()
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def _load_keywords(self) -> Dict:
        """加载关键词配置"""
        keywords_file = Path("config/keywords.yaml")
        if keywords_file.exists():
            with open(keywords_file, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}
    
    def collect(self) -> List[Dict]:
        """采集 RSS 数据"""
        rss_config = self.config.get('collectors', {}).get('rss', {})
        
        if not rss_config.get('enabled', False):
            logger.info("RSS collector is disabled")
            return []
        
        signals = []
        feeds = rss_config.get('feeds', [])
        
        for feed_config in feeds:
            try:
                feed_url = feed_config.get('url')
                feed_name = feed_config.get('name', feed_url)
                
                logger.info(f"Fetching RSS feed: {feed_name}")
                
                feed = feedparser.parse(feed_url)
                
                if feed.bozo:
                    logger.warning(f"Error parsing feed {feed_name}: {feed.bozo_exception}")
                    continue
                
                # 只处理最近 7 天的文章
                cutoff_date = datetime.now() - timedelta(days=7)
                
                for entry in feed.entries[:50]:  # 限制每次最多处理 50 条
                    try:
                        # 解析日期
                        entry_date = self._parse_date(entry)
                        if entry_date and entry_date < cutoff_date:
                            continue
                        
                        signal = self._process_entry(entry, feed_name)
                        if signal:
                            signals.append(signal)
                    
                    except Exception as e:
                        logger.warning(f"Error processing entry: {e}")
                        continue
                
                # 遵守礼貌爬取
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error fetching feed {feed_config.get('name')}: {e}")
                continue
        
        logger.info(f"Collected {len(signals)} signals from RSS feeds")
        return signals
    
    def _parse_date(self, entry) -> Optional[datetime]:
        """解析条目日期"""
        try:
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                return datetime(*entry.published_parsed[:6])
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                return datetime(*entry.updated_parsed[:6])
            elif hasattr(entry, 'created_parsed') and entry.created_parsed:
                return datetime(*entry.created_parsed[:6])
        except Exception:
            pass
        return None
    
    def _process_entry(self, entry, feed_name: str) -> Optional[Dict]:
        """处理 RSS 条目，提取信号"""
        try:
            title = entry.get('title', '')
            summary = entry.get('summary', '') or entry.get('description', '') or ''
            
            # 跳过空标题
            if not title:
                return None
            
            full_text = title + ' ' + summary
            
            # 检查是否包含 AI/创业相关关键词
            if not self._is_relevant(full_text):
                return None
            
            # 提取关键词
            matched_keywords = self._extract_keywords(full_text)
            
            # 计算信号强度
            signal_score = self._calculate_signal_score(entry, matched_keywords, feed_name)
            
            # 分类
            category = self._classify(full_text)
            
            # 获取链接
            link = entry.get('link', '')
            if hasattr(entry, 'links') and entry.links:
                link = entry.links[0].get('href', link)
            
            # 获取作者
            author = entry.get('author', '')
            if hasattr(entry, 'authors') and entry.authors:
                author = entry.authors[0].get('name', author)
            
            signal = {
                'title': title[:500],  # 限制标题长度
                'content': summary[:2000] if summary else '',
                'source': f'rss_{feed_name.lower().replace(" ", "_")}',
                'source_id': f'rss_{hash(link)}' if link else f'rss_{hash(title)}',
                'url': link,
                'author': author or 'unknown',
                'category': category,
                'signal_score': signal_score,
                'engagement_score': 50,  # RSS 无法获取互动数据，给默认值
                'pain_score': self._calculate_pain_score(full_text),
                'payment_intent_score': self._calculate_payment_intent(full_text),
                'keywords': matched_keywords,
                'metadata': {
                    'feed_name': feed_name,
                    'published': self._parse_date(entry).isoformat() if self._parse_date(entry) else None
                }
            }
            
            return signal
            
        except Exception as e:
            logger.warning(f"Error processing entry: {e}")
            return None
    
    def _is_relevant(self, text: str) -> bool:
        """检查内容是否相关（AI/创业/工具相关）"""
        relevant_keywords = [
            'ai', 'artificial intelligence', 'machine learning', 'llm',
            'startup', 'saas', 'tool', 'software', 'app', 'product',
            'launch', 'release', 'automation', 'productivity',
            'indie hacker', 'maker', 'build', 'ship'
        ]
        text_lower = text.lower()
        return any(kw in text_lower for kw in relevant_keywords)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """从文本中提取匹配的关键词"""
        matched = []
        text_lower = text.lower()
        
        keyword_groups = [
            'high_value_keywords',
            'pain_point_keywords',
            'demand_keywords',
            'alternative_keywords'
        ]
        
        for group in keyword_groups:
            keywords = self.keywords.get(group, [])
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    matched.append(keyword)
        
        return list(set(matched))
    
    def _calculate_signal_score(self, entry, keywords: List[str], feed_name: str) -> float:
        """计算信号总分（0-100）"""
        # 基础分（50 分）
        base_score = 50
        
        # 关键词匹配（最多 30 分）
        keyword_score = min(len(keywords) * 10, 30)
        
        # 来源加权（Product Hunt 和 Indie Hackers 权重更高）
        source_bonus = 0
        if 'product hunt' in feed_name.lower():
            source_bonus = 10
        elif 'indie hacker' in feed_name.lower():
            source_bonus = 10
        
        # 标题长度适中加分（太短可能信息不足，太长可能是点击诱饵）
        title = entry.get('title', '')
        if 20 < len(title) < 100:
            base_score += 10
        
        total = base_score + keyword_score + source_bonus
        return min(total, 100)
    
    def _calculate_pain_score(self, text: str) -> float:
        """计算痛点强度分数（0-100）"""
        pain_keywords = self.keywords.get('pain_point_keywords', [])
        text_lower = text.lower()
        
        matches = sum(1 for kw in pain_keywords if kw.lower() in text_lower)
        return min(matches * 15, 100)
    
    def _calculate_payment_intent(self, text: str) -> float:
        """计算付费意愿分数（0-100）"""
        payment_keywords = self.keywords.get('high_value_keywords', [])
        text_lower = text.lower()
        
        matches = sum(1 for kw in payment_keywords if kw.lower() in text_lower)
        return min(matches * 20, 100)
    
    def _classify(self, text: str) -> str:
        """分类文本"""
        category_keywords = self.keywords.get('category_keywords', {})
        text_lower = text.lower()
        
        scores = {}
        for category, keywords in category_keywords.items():
            score = sum(1 for kw in keywords if kw.lower() in text_lower)
            scores[category] = score
        
        if scores and max(scores.values()) > 0:
            return max(scores, key=scores.get)
        
        return '其他'
