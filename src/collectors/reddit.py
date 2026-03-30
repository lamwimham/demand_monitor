"""
Reddit 数据采集器 - 使用官方 PRAW API
"""
import praw
from typing import List, Dict, Optional
from datetime import datetime
from loguru import logger
import yaml
from pathlib import Path


class RedditCollector:
    """Reddit 数据采集器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        self.reddit = self._init_reddit()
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
    
    def _init_reddit(self) -> Optional[praw.Reddit]:
        """初始化 Reddit API 客户端"""
        reddit_config = self.config.get('collectors', {}).get('reddit', {})
        
        if not reddit_config.get('enabled', False):
            logger.info("Reddit collector is disabled")
            return None
        
        try:
            reddit = praw.Reddit(
                client_id=reddit_config.get('client_id', ''),
                client_secret=reddit_config.get('client_secret', ''),
                user_agent=reddit_config.get('user_agent', 'demand_monitor/1.0')
            )
            # 测试连接
            reddit.user.me()
            logger.info("Reddit API initialized successfully")
            return reddit
        except Exception as e:
            logger.error(f"Failed to initialize Reddit API: {e}")
            return None
    
    def collect(self) -> List[Dict]:
        """采集 Reddit 数据"""
        if not self.reddit:
            logger.warning("Reddit collector not initialized")
            return []
        
        signals = []
        reddit_config = self.config.get('collectors', {}).get('reddit', {})
        subreddits = reddit_config.get('subreddits', [])
        search_queries = reddit_config.get('search_queries', [])
        
        for subreddit_name in subreddits:
            try:
                subreddit = self.reddit.subreddit(subreddit_name)
                logger.info(f"Searching in r/{subreddit_name}")
                
                for query in search_queries:
                    try:
                        # 搜索帖子（按时间排序，获取最新）
                        posts = subreddit.search(
                            query,
                            sort='new',
                            time_filter='week',  # 只搜索最近一周
                            limit=10
                        )
                        
                        for post in posts:
                            signal = self._process_post(post, query)
                            if signal:
                                signals.append(signal)
                        
                        # 搜索评论
                        comments = subreddit.search(
                            query,
                            sort='new',
                            time_filter='week',
                            limit=20
                        )
                        
                        # 注意：comments 搜索返回的也是帖子，需要获取评论
                        # 这里简化处理，只处理帖子
                        
                    except Exception as e:
                        logger.warning(f"Error searching '{query}' in r/{subreddit_name}: {e}")
                        continue
                
            except Exception as e:
                logger.error(f"Error processing r/{subreddit_name}: {e}")
                continue
            
            # 遵守 API 限流
            import time
            time.sleep(1)
        
        logger.info(f"Collected {len(signals)} signals from Reddit")
        return signals
    
    def _process_post(self, post, query: str) -> Optional[Dict]:
        """处理帖子，提取信号"""
        try:
            # 跳过低质量帖子
            if post.score < 1:  # 至少要有 1 个 upvote
                return None
            
            # 跳过已删除或移除的帖子
            if post.author is None:
                return None
            
            # 提取关键词匹配
            matched_keywords = self._extract_keywords(post.title + ' ' + (post.selftext or ''))
            
            # 计算信号强度
            signal_score = self._calculate_signal_score(post, matched_keywords)
            
            # 分类
            category = self._classify(post.title + ' ' + (post.selftext or ''))
            
            signal = {
                'title': post.title,
                'content': post.selftext[:2000] if post.selftext else '',  # 限制长度
                'source': 'reddit',
                'source_id': f'reddit_{post.id}',
                'url': f'https://www.reddit.com{post.permalink}',
                'author': str(post.author),
                'category': category,
                'signal_score': signal_score,
                'engagement_score': self._calculate_engagement_score(post),
                'pain_score': self._calculate_pain_score(post.title + ' ' + (post.selftext or '')),
                'payment_intent_score': self._calculate_payment_intent(post.title + ' ' + (post.selftext or '')),
                'keywords': matched_keywords,
                'metadata': {
                    'subreddit': post.subreddit.display_name,
                    'score': post.score,
                    'num_comments': post.num_comments,
                    'created_utc': datetime.utcfromtimestamp(post.created_utc).isoformat()
                }
            }
            
            return signal
            
        except Exception as e:
            logger.warning(f"Error processing post {post.id}: {e}")
            return None
    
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
        
        return list(set(matched))  # 去重
    
    def _calculate_signal_score(self, post, keywords: List[str]) -> float:
        """计算信号总分（0-100）"""
        # 基础分：upvote 数（最多 40 分）
        upvote_score = min(post.score / 10, 40)
        
        # 评论数（最多 20 分）
        comment_score = min(post.num_comments / 5, 20)
        
        # 关键词匹配（最多 40 分）
        keyword_score = min(len(keywords) * 10, 40)
        
        total = upvote_score + comment_score + keyword_score
        return min(total, 100)
    
    def _calculate_engagement_score(self, post) -> float:
        """计算互动分数（0-100）"""
        # upvote 权重 0.6，评论权重 0.4
        upvote_norm = min(post.score / 50, 100)  # 50 个 upvote 满分
        comment_norm = min(post.num_comments / 20, 100)  # 20 条评论满分
        
        return upvote_norm * 0.6 + comment_norm * 0.4
    
    def _calculate_pain_score(self, text: str) -> float:
        """计算痛点强度分数（0-100）"""
        pain_keywords = self.keywords.get('pain_point_keywords', [])
        text_lower = text.lower()
        
        matches = sum(1 for kw in pain_keywords if kw.lower() in text_lower)
        return min(matches * 15, 100)  # 每个痛点词 15 分，最多 100
    
    def _calculate_payment_intent(self, text: str) -> float:
        """计算付费意愿分数（0-100）"""
        payment_keywords = self.keywords.get('high_value_keywords', [])
        text_lower = text.lower()
        
        matches = sum(1 for kw in payment_keywords if kw.lower() in text_lower)
        return min(matches * 20, 100)  # 每个付费词 20 分，最多 100
    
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
