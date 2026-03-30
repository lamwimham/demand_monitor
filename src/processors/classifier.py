"""
数据分类器 - 基于关键词的信号分类
"""
from typing import List, Dict, Tuple
from loguru import logger
import yaml
from pathlib import Path


class SignalClassifier:
    """信号分类器"""
    
    def __init__(self, config_path: str = "config/keywords.yaml"):
        self.keywords = self._load_keywords(config_path)
    
    def _load_keywords(self, config_path: str) -> Dict:
        """加载关键词配置"""
        keywords_file = Path(config_path)
        if not keywords_file.exists():
            logger.warning(f"Keywords file not found: {config_path}")
            return {'category_keywords': {}}
        
        with open(keywords_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def classify(self, signal: Dict) -> str:
        """
        对信号进行分类
        
        Args:
            signal: 信号字典
        
        Returns:
            分类名称
        """
        text = self._get_text(signal)
        return self.classify_text(text)
    
    def classify_text(self, text: str) -> str:
        """
        对文本进行分类
        
        Args:
            text: 待分类文本
        
        Returns:
            分类名称
        """
        if not text:
            return '其他'
        
        text_lower = text.lower()
        category_keywords = self.keywords.get('category_keywords', {})
        
        scores: Dict[str, int] = {}
        
        for category, keywords in category_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    score += 1
            scores[category] = score
        
        if not scores or max(scores.values()) == 0:
            return '其他'
        
        # 返回得分最高的分类
        best_category = max(scores, key=scores.get)
        
        # 如果有多个分类得分相同，返回第一个
        return best_category
    
    def classify_batch(self, signals: List[Dict]) -> List[Dict]:
        """
        批量分类信号
        
        Args:
            signals: 信号列表
        
        Returns:
            添加分类后的信号列表
        """
        for signal in signals:
            signal['category'] = self.classify(signal)
        return signals
    
    def get_category_distribution(self, signals: List[Dict]) -> Dict[str, int]:
        """
        获取分类分布统计
        
        Args:
            signals: 信号列表
        
        Returns:
            分类计数字典
        """
        distribution = {}
        for signal in signals:
            category = signal.get('category', '其他')
            distribution[category] = distribution.get(category, 0) + 1
        return distribution
    
    def _get_text(self, signal: Dict) -> str:
        """获取信号文本用于分类"""
        title = signal.get('title', '')
        content = signal.get('content', '')
        keywords = signal.get('keywords', [])
        
        # 组合所有文本
        text = f"{title} {content}"
        
        # 添加关键词（提高分类准确性）
        if keywords:
            text += " " + " ".join(keywords)
        
        return text
