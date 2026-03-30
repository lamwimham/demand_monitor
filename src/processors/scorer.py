"""
信号评分器 - 综合计算信号强度
"""
from typing import List, Dict
from loguru import logger
import yaml
from pathlib import Path


class SignalScorer:
    """信号评分器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        scorer_config = self.config.get('processors', {}).get('scorer', {})
        self.weights = scorer_config.get('weights', {
            'engagement': 0.3,
            'pain_level': 0.3,
            'payment_intent': 0.4
        })
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        config_file = Path(config_path)
        if not config_file.exists():
            return {
                'processors': {
                    'scorer': {
                        'weights': {
                            'engagement': 0.3,
                            'pain_level': 0.3,
                            'payment_intent': 0.4
                        }
                    }
                }
            }
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def calculate_score(self, signal: Dict) -> float:
        """
        计算信号综合分数
        
        Args:
            signal: 信号字典（应包含 engagement_score, pain_score, payment_intent_score）
        
        Returns:
            综合分数（0-100）
        """
        engagement = signal.get('engagement_score', 0)
        pain = signal.get('pain_score', 0)
        payment = signal.get('payment_intent_score', 0)
        
        # 加权计算
        score = (
            engagement * self.weights.get('engagement', 0.3) +
            pain * self.weights.get('pain_level', 0.3) +
            payment * self.weights.get('payment_intent', 0.4)
        )
        
        # 确保在 0-100 范围内
        return max(0, min(100, score))
    
    def score_batch(self, signals: List[Dict]) -> List[Dict]:
        """
        批量计算信号分数
        
        Args:
            signals: 信号列表
        
        Returns:
            添加综合分数后的信号列表
        """
        for signal in signals:
            signal['signal_score'] = self.calculate_score(signal)
        return signals
    
    def rank_signals(self, signals: List[Dict], limit: int = None) -> List[Dict]:
        """
        对信号进行排名
        
        Args:
            signals: 信号列表
            limit: 返回前 N 个
        
        Returns:
            按分数降序排列的信号列表
        """
        # 先计算分数（如果还没计算）
        for signal in signals:
            if 'signal_score' not in signal:
                signal['signal_score'] = self.calculate_score(signal)
        
        # 排序
        ranked = sorted(signals, key=lambda x: x.get('signal_score', 0), reverse=True)
        
        if limit:
            return ranked[:limit]
        
        return ranked
    
    def get_score_distribution(self, signals: List[Dict]) -> Dict[str, int]:
        """
        获取分数分布统计
        
        Args:
            signals: 信号列表
        
        Returns:
            分数段计数字典
        """
        distribution = {
            'excellent (90-100)': 0,
            'good (70-89)': 0,
            'medium (50-69)': 0,
            'low (0-49)': 0
        }
        
        for signal in signals:
            score = signal.get('signal_score', 0)
            if score >= 90:
                distribution['excellent (90-100)'] += 1
            elif score >= 70:
                distribution['good (70-89)'] += 1
            elif score >= 50:
                distribution['medium (50-69)'] += 1
            else:
                distribution['low (0-49)'] += 1
        
        return distribution
    
    def filter_by_threshold(self, signals: List[Dict], threshold: float = 70) -> List[Dict]:
        """
        按分数阈值过滤信号
        
        Args:
            signals: 信号列表
            threshold: 分数阈值
        
        Returns:
            分数高于阈值的信号列表
        """
        return [s for s in signals if s.get('signal_score', 0) >= threshold]
    
    def explain_score(self, signal: Dict) -> Dict:
        """
        解释信号分数构成
        
        Args:
            signal: 信号字典
        
        Returns:
            分数解释字典
        """
        engagement = signal.get('engagement_score', 0)
        pain = signal.get('pain_score', 0)
        payment = signal.get('payment_intent_score', 0)
        total = self.calculate_score(signal)
        
        return {
            'total_score': round(total, 2),
            'breakdown': {
                'engagement': {
                    'score': round(engagement, 2),
                    'weight': self.weights.get('engagement', 0.3),
                    'contribution': round(engagement * self.weights.get('engagement', 0.3), 2)
                },
                'pain_level': {
                    'score': round(pain, 2),
                    'weight': self.weights.get('pain_level', 0.3),
                    'contribution': round(pain * self.weights.get('pain_level', 0.3), 2)
                },
                'payment_intent': {
                    'score': round(payment, 2),
                    'weight': self.weights.get('payment_intent', 0.4),
                    'contribution': round(payment * self.weights.get('payment_intent', 0.4), 2)
                }
            },
            'keywords': signal.get('keywords', []),
            'category': signal.get('category', '其他')
        }
