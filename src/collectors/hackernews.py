"""
Hacker News 数据采集器 - 使用官方 API
"""
import requests
from typing import List, Dict, Optional
from datetime import datetime
from loguru import logger
import yaml
from pathlib import Path


class HackerNewsCollector:
    """Hacker News 数据采集器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        self.keywords = self._load_keywords()
        self.api_base = "https://hacker-news.firebaseio.com/v0"
    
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
        """采集 Hacker News 数据"""
        hn_config = self.config.get('collectors', {}).get('hackernews', {})
        
        if not hn_config.get('enabled', False):
            logger.info("Hacker News collector is disabled")
            return []
        
        signals = []
        max_stories = hn_config.get('max_stories', 100)
        min_score = hn_config.get('min_score', 10)
        
        try:
            # 获取最新故事列表
            new_stories = self._get_stories('newstories', max_stories)
            
            for story_id in new_stories:
                try:
                    story = self._get_item(story_id)
                    
                    if not story:
                        continue
                    
                    # 过滤低分故事
                    if story.get('score', 0) < min_score:
                        continue
                    
                    signal = self._process_story(story)
                    if signal:
                        signals.append(signal)
                        
                except Exception as e:
                    logger.warning(f"Error processing story {story_id}: {e}")
                    continue
            
            # 也采集 Ask HN 帖子
            ask_stories = self._get_stories('askstories', 50)
            for story_id in ask_stories[:20]:  # 只取前 20 个
                try:
                    story = self._get_item(story_id)
                    if story:
                        signal = self._process_story(story, is_ask_hn=True)
                        if signal:
                            signals.append(signal)
                except Exception as e:
                    logger.warning(f"Error processing Ask HN story {story_id}: {e}")
                    continue
            
            logger.info(f"Collected {len(signals)} signals from Hacker News")
            
        except Exception as e:
            logger.error(f"Error collecting from Hacker News: {e}")
        
        return signals
    
    def _get_stories(self, story_type: str, limit: int) -> List[int]:
        """获取故事 ID 列表"""
        url = f"{self.api_base}/{story_type}.json"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()[:limit]
    
    def _get_item(self, item_id: int) -> Optional[Dict]:
        """获取项目详情"""
        url = f"{self.api_base}/item/{item_id}.json"
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.debug(f"Error fetching item {item_id}: {e}")
        return None
    
    def _process_story(self, story: Dict, is_ask_hn: bool = False) -> Optional[Dict]:
        """处理故事，提取信号"""
        try:
            title = story.get('title', '')
            text = story.get('text', '') or ''
            
            # 跳过没有标题的
            if not title:
                return None
            
            # 检查是否包含 AI 相关关键词
            full_text = title + ' ' + text
            if not self._is_relevant(full_text):
                # 如果是 Ask HN，降低相关性要求
                if not is_ask_hn:
                    return None
            
            # 提取关键词
            matched_keywords = self._extract_keywords(full_text)
            
            # 计算信号强度
            signal_score = self._calculate_signal_score(story, matched_keywords, is_ask_hn)
            
            # 分类
            category = self._classify(full_text)
            
            signal = {
                'title': title,
                'content': text[:2000] if text else '',
                'source': 'hackernews',
                'source_id': f'hn_{story["id"]}',
                'url': f"https://news.ycombinator.com/item?id={story['id']}",
                'author': story.get('by', 'anonymous'),
                'category': category,
                'signal_score': signal_score,
                'engagement_score': self._calculate_engagement_score(story),
                'pain_score': self._calculate_pain_score(full_text),
                'payment_intent_score': self._calculate_payment_intent(full_text),
                'keywords': matched_keywords,
                'metadata': {
                    'score': story.get('score', 0),
                    'descendants': story.get('descendants', 0),
                    'type': story.get('type', 'story'),
                    'created_utc': datetime.utcfromtimestamp(story.get('time', 0)).isoformat()
                }
            }
            
            return signal
            
        except Exception as e:
            logger.warning(f"Error processing story {story.get('id')}: {e}")
            return None
    
    def _is_relevant(self, text: str) -> bool:
        """检查内容是否相关（AI/创业/工具相关）"""
        relevant_keywords = [
            'ai', 'artificial intelligence', 'machine learning', 'llm',
            'startup', 'saas', 'tool', 'software', 'app',
            'automation', 'productivity', 'api', 'developer'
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
    
    def _calculate_signal_score(self, story: Dict, keywords: List[str], is_ask_hn: bool = False) -> float:
        """计算信号总分（0-100）"""
        # 基础分：分数（最多 40 分）
        score_norm = min(story.get('score', 0) / 20, 40)
        
        # 评论数（最多 20 分）
        comments = story.get('descendants', 0)
        comment_score = min(comments / 10, 20)
        
        # 关键词匹配（最多 40 分）
        keyword_score = min(len(keywords) * 10, 40)
        
        # Ask HN 额外加分（因为通常是需求讨论）
        ask_bonus = 10 if is_ask_hn else 0
        
        total = score_norm + comment_score + keyword_score + ask_bonus
        return min(total, 100)
    
    def _calculate_engagement_score(self, story: Dict) -> float:
        """计算互动分数（0-100）"""
        score = story.get('score', 0)
        comments = story.get('descendants', 0)
        
        score_norm = min(score / 100, 100)  # 100 分满分
        comment_norm = min(comments / 50, 100)  # 50 条评论满分
        
        return score_norm * 0.6 + comment_norm * 0.4
    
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
