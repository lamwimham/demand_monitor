"""
数据去重模块 - 基于文本相似度的去重
"""
from typing import List, Dict
from loguru import logger
import yaml
from pathlib import Path
from datetime import datetime, timedelta

try:
    from fuzzywuzzy import fuzz
except ImportError:
    logger.warning("fuzzywuzzy not installed, using simple deduplication")
    fuzz = None


class Deduplicator:
    """数据去重器"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self._load_config(config_path)
        dedup_config = self.config.get('processors', {}).get('dedup', {})
        self.similarity_threshold = dedup_config.get('similarity_threshold', 0.85)
        self.time_window = dedup_config.get('time_window', 86400)  # 默认 24 小时
    
    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        config_file = Path(config_path)
        if not config_file.exists():
            # 返回默认配置
            return {
                'processors': {
                    'dedup': {
                        'similarity_threshold': 0.85,
                        'time_window': 86400
                    }
                }
            }
        
        with open(config_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def deduplicate(self, signals: List[Dict], existing_signals: List[Dict] = None) -> List[Dict]:
        """
        去重信号列表
        
        Args:
            signals: 新采集的信号列表
            existing_signals: 数据库中已有的信号（用于跨批次去重）
        
        Returns:
            去重后的信号列表
        """
        if not signals:
            return []
        
        logger.info(f"Deduplicating {len(signals)} signals")
        
        # 如果没有已有信号，只在当前批次内去重
        if not existing_signals:
            existing_signals = []
        
        unique_signals = []
        cutoff_time = datetime.now() - timedelta(seconds=self.time_window)
        
        for signal in signals:
            # 检查是否与已有信号重复
            is_duplicate = False
            
            # 首先检查 source_id（精确匹配）
            for existing in existing_signals:
                if signal.get('source_id') == existing.get('source_id'):
                    is_duplicate = True
                    logger.debug(f"Duplicate source_id: {signal.get('source_id')}")
                    break
            
            if is_duplicate:
                continue
            
            # 然后检查文本相似度
            for existing in existing_signals + unique_signals:
                if self._is_duplicate(signal, existing):
                    is_duplicate = True
                    logger.debug(f"Duplicate by similarity: {signal.get('title')[:50]}")
                    break
            
            if not is_duplicate:
                unique_signals.append(signal)
        
        logger.info(f"After deduplication: {len(unique_signals)} signals (removed {len(signals) - len(unique_signals)})")
        return unique_signals
    
    def _is_duplicate(self, signal1: Dict, signal2: Dict) -> bool:
        """判断两个信号是否重复"""
        # 检查时间窗口
        # 这里简化处理，实际应该解析 created_at 字段
        
        # 获取文本内容
        text1 = self._get_comparison_text(signal1)
        text2 = self._get_comparison_text(signal2)
        
        if not text1 or not text2:
            return False
        
        # 计算相似度
        similarity = self._calculate_similarity(text1, text2)
        
        return similarity >= self.similarity_threshold
    
    def _get_comparison_text(self, signal: Dict) -> str:
        """获取用于比较的文本"""
        title = signal.get('title', '')
        content = signal.get('content', '')
        
        # 组合标题和内容
        text = f"{title} {content}"
        
        # 清理文本
        text = ' '.join(text.lower().split())  # 转小写，规范化空格
        
        return text[:1000]  # 限制长度
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """计算两个文本的相似度"""
        if fuzz:
            # 使用 fuzzywuzzy
            # 组合多种相似度算法
            ratio = fuzz.ratio(text1, text2) / 100
            partial_ratio = fuzz.partial_ratio(text1, text2) / 100
            token_sort_ratio = fuzz.token_sort_ratio(text1, text2) / 100
            
            # 取最高值
            similarity = max(ratio, partial_ratio, token_sort_ratio)
        else:
            # 简单实现：Jaccard 相似度
            words1 = set(text1.split())
            words2 = set(text2.split())
            
            if not words1 or not words2:
                return 0
            
            intersection = len(words1 & words2)
            union = len(words1 | words2)
            
            similarity = intersection / union if union > 0 else 0
        
        return similarity
    
    def find_similar_signals(self, signal: Dict, existing_signals: List[Dict], 
                            top_k: int = 5) -> List[Dict]:
        """
        查找与给定信号相似的已有信号
        
        Args:
            signal: 查询信号
            existing_signals: 已有信号列表
            top_k: 返回最相似的 K 个
        
        Returns:
            相似信号列表（按相似度降序）
        """
        if not existing_signals:
            return []
        
        similarities = []
        query_text = self._get_comparison_text(signal)
        
        for existing in existing_signals:
            existing_text = self._get_comparison_text(existing)
            if existing_text:
                sim = self._calculate_similarity(query_text, existing_text)
                similarities.append((sim, existing))
        
        # 按相似度排序
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        # 返回 top_k
        return [sig for sim, sig in similarities[:top_k] if sim > 0.5]
