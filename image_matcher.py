"""
图片相似度检测系统
支持多种算法：感知哈希、特征匹配、颜色直方图、深度学习特征
"""

import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple, Dict, Optional
import hashlib
from dataclasses import dataclass
from enum import Enum


class MatchMethod(Enum):
    """匹配方法枚举"""
    PHASH = "perceptual_hash"          # 感知哈希（最快，适合完全相同或轻微变化的图片）
    HISTOGRAM = "histogram"             # 颜色直方图（快速，适合颜色相似的图片）
    FEATURE_ORB = "feature_orb"        # ORB特征匹配（中速，适合有形变的图片）
    FEATURE_SIFT = "feature_sift"      # SIFT特征匹配（较慢但更准确）
    TEMPLATE = "template_matching"      # 模板匹配（适合查找子图）
    SSIM = "structural_similarity"      # 结构相似度（适合评估图片质量）
    COMBINED = "combined"               # 组合多种方法


@dataclass
class MatchResult:
    """匹配结果"""
    image_path: str
    similarity: float
    method: str
    match_details: Dict = None
    
    def __repr__(self):
        return f"MatchResult(path='{Path(self.image_path).name}', similarity={self.similarity:.4f}, method={self.method})"


class ImageMatcher:
    """图片匹配器"""
    
    def __init__(self, method: MatchMethod = MatchMethod.COMBINED):
        """
        初始化图片匹配器
        
        Args:
            method: 使用的匹配方法
        """
        self.method = method
        self.database_images = []
        self.database_features = []
        
    def add_database_images(self, image_paths: List[str]) -> None:
        """
        添加数据库图片
        
        Args:
            image_paths: 图片路径列表
        """
        print(f"正在加载 {len(image_paths)} 张数据库图片...")
        
        for path in image_paths:
            try:
                img = cv2.imread(path)
                if img is None:
                    print(f"警告: 无法读取图片 {path}")
                    continue
                
                self.database_images.append({
                    'path': path,
                    'image': img
                })
                print(f"读取到{path}, {img.shape}")
                
            except Exception as e:
                print(f"错误: 读取 {path} 失败 - {e}")
        
        print(f"成功加载 {len(self.database_images)} 张图片")
    
    def find_match(self, query_image_path: str, top_k: int = 5) -> List[MatchResult]:
        """
        查找最匹配的图片
        
        Args:
            query_image_path: 查询图片路径
            top_k: 返回前k个最相似的结果
            
        Returns:
            匹配结果列表，按相似度降序排列
        """
        query_img = cv2.imread(query_image_path)
        if query_img is None:
            raise ValueError(f"无法读取查询图片: {query_image_path}")
        
        if len(self.database_images) == 0:
            raise ValueError("数据库为空，请先添加图片")
        
        # 根据方法选择匹配算法
        if self.method == MatchMethod.PHASH:
            results = self._match_perceptual_hash(query_img)
        elif self.method == MatchMethod.HISTOGRAM:
            results = self._match_histogram(query_img)
        elif self.method == MatchMethod.FEATURE_ORB:
            results = self._match_orb_features(query_img)
        elif self.method == MatchMethod.FEATURE_SIFT:
            results = self._match_sift_features(query_img)
        elif self.method == MatchMethod.TEMPLATE:
            results = self._match_template(query_img)
        elif self.method == MatchMethod.SSIM:
            results = self._match_ssim(query_img)
        elif self.method == MatchMethod.COMBINED:
            results = self._match_combined(query_img)
        else:
            raise ValueError(f"不支持的方法: {self.method}")
        
        # 按相似度降序排序并返回top_k
        results.sort(key=lambda x: x.similarity, reverse=True)
        print("匹配结果", [(x.image_path, x.similarity) for x in results])
        return results[:top_k]
    
    def _compute_phash(self, img: np.ndarray, hash_size: int = 8) -> str:
        """
        计算感知哈希
        
        Args:
            img: 输入图片
            hash_size: 哈希大小
            
        Returns:
            哈希字符串
        """
        # 转换为灰度图
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 缩放到hash_size+1以便计算DCT
        resized = cv2.resize(gray, (hash_size + 1, hash_size))
        
        # 计算水平差异
        diff = resized[:, 1:] > resized[:, :-1]
        
        # 转换为哈希字符串
        return ''.join(['1' if d else '0' for row in diff for d in row])
    
    def _hamming_distance(self, hash1: str, hash2: str) -> int:
        """计算汉明距离"""
        return sum(c1 != c2 for c1, c2 in zip(hash1, hash2))
    
    def _match_perceptual_hash(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用感知哈希匹配"""
        query_hash = self._compute_phash(query_img)
        results = []
        
        for db_item in self.database_images:
            db_hash = self._compute_phash(db_item['image'])
            distance = self._hamming_distance(query_hash, db_hash)
            
            # 转换为相似度 (0-1)，距离越小相似度越高
            max_distance = len(query_hash)
            similarity = 1.0 - (distance / max_distance)
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=similarity,
                method='perceptual_hash',
                match_details={'hamming_distance': distance}
            ))
        
        return results
    
    def _match_histogram(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用颜色直方图匹配"""
        # 计算查询图片的颜色直方图
        query_hist = self._compute_color_histogram(query_img)
        results = []
        
        for db_item in self.database_images:
            db_hist = self._compute_color_histogram(db_item['image'])
            
            # 使用相关性方法比较直方图
            similarity = cv2.compareHist(query_hist, db_hist, cv2.HISTCMP_CORREL)
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=max(0.0, similarity),  # 确保非负
                method='histogram'
            ))
        
        return results
    
    def _compute_color_histogram(self, img: np.ndarray) -> np.ndarray:
        """计算颜色直方图"""
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # 计算直方图
        hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 8, 8], 
                           [0, 180, 0, 256, 0, 256])
        
        # 归一化
        hist = cv2.normalize(hist, hist).flatten()
        
        return hist
    
    def _match_orb_features(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用ORB特征匹配"""
        orb = cv2.ORB_create(nfeatures=2000)
        
        # 提取查询图片的特征
        kp1, des1 = orb.detectAndCompute(query_img, None)
        
        if des1 is None:
            print("警告: 查询图片未检测到特征点")
            return [MatchResult(db_item['path'], 0.0, 'feature_orb') 
                   for db_item in self.database_images]
        
        # 创建BFMatcher
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        results = []
        
        for db_item in self.database_images:
            kp2, des2 = orb.detectAndCompute(db_item['image'], None)
            
            if des2 is None:
                results.append(MatchResult(
                    image_path=db_item['path'],
                    similarity=0.0,
                    method='feature_orb'
                ))
                continue
            
            # 特征匹配
            matches = bf.match(des1, des2)
            
            # 计算相似度
            if len(matches) > 0:
                # 使用匹配点数量和距离计算相似度
                good_matches = [m for m in matches if m.distance < 50]
                similarity = len(good_matches) / max(len(kp1), len(kp2))
            else:
                similarity = 0.0
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=min(1.0, similarity),
                method='feature_orb',
                match_details={
                    'total_matches': len(matches),
                    'good_matches': len(good_matches) if len(matches) > 0 else 0
                }
            ))
        
        return results
    
    def _match_sift_features(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用SIFT特征匹配"""
        try:
            sift = cv2.SIFT_create()
        except AttributeError:
            print("警告: SIFT不可用，使用ORB代替")
            return self._match_orb_features(query_img)
        
        # 提取查询图片的特征
        kp1, des1 = sift.detectAndCompute(query_img, None)
        
        if des1 is None:
            print("警告: 查询图片未检测到SIFT特征点")
            return [MatchResult(db_item['path'], 0.0, 'feature_sift') 
                   for db_item in self.database_images]
        
        # 创建FLANN匹配器
        FLANN_INDEX_KDTREE = 1
        index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
        search_params = dict(checks=50)
        flann = cv2.FlannBasedMatcher(index_params, search_params)
        
        results = []
        
        for db_item in self.database_images:
            kp2, des2 = sift.detectAndCompute(db_item['image'], None)
            
            if des2 is None:
                results.append(MatchResult(
                    image_path=db_item['path'],
                    similarity=0.0,
                    method='feature_sift'
                ))
                continue
            
            # 特征匹配
            matches = flann.knnMatch(des1, des2, k=2)
            
            # 使用Lowe's ratio test筛选好的匹配
            good_matches = []
            for pair in matches:
                if len(pair) == 2:
                    m, n = pair
                    if m.distance < 0.7 * n.distance:
                        good_matches.append(m)
            
            # 计算相似度
            similarity = len(good_matches) / max(len(kp1), len(kp2))
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=min(1.0, similarity),
                method='feature_sift',
                match_details={
                    'total_matches': len(matches),
                    'good_matches': len(good_matches)
                }
            ))
        
        return results
    
    def _match_template(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用模板匹配"""
        results = []
        
        for db_item in self.database_images:
            db_img = db_item['image']
            
            # 如果查询图片更大，交换
            if query_img.shape[0] * query_img.shape[1] > db_img.shape[0] * db_img.shape[1]:
                template = cv2.resize(db_img, 
                                     (min(db_img.shape[1], query_img.shape[1]), 
                                      min(db_img.shape[0], query_img.shape[0])))
                image = query_img
            else:
                template = cv2.resize(query_img,
                                     (min(query_img.shape[1], db_img.shape[1]),
                                      min(query_img.shape[0], db_img.shape[0])))
                image = db_img
            
            # 模板匹配
            result = cv2.matchTemplate(image, template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(result)
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=max(0.0, max_val),
                method='template_matching',
                match_details={'max_correlation': max_val}
            ))
        
        return results
    
    def _match_ssim(self, query_img: np.ndarray) -> List[MatchResult]:
        """使用结构相似度匹配"""
        from skimage.metrics import structural_similarity as ssim
        
        # 转换为灰度图
        query_gray = cv2.cvtColor(query_img, cv2.COLOR_BGR2GRAY)
        results = []
        
        for db_item in self.database_images:
            db_gray = cv2.cvtColor(db_item['image'], cv2.COLOR_BGR2GRAY)
            
            # 调整大小使其一致
            if query_gray.shape != db_gray.shape:
                db_gray = cv2.resize(db_gray, (query_gray.shape[1], query_gray.shape[0]))
            
            # 计算SSIM
            similarity = ssim(query_gray, db_gray)
            
            results.append(MatchResult(
                image_path=db_item['path'],
                similarity=max(0.0, (similarity + 1) / 2),  # 转换到0-1范围
                method='ssim'
            ))
        
        return results
    
    def _match_combined(self, query_img: np.ndarray) -> List[MatchResult]:
        """组合多种方法的匹配"""
        print("使用组合方法匹配...")
        
        # 使用多种快速方法
        methods = [
            # (self._match_perceptual_hash, 0.3),
            # (self._match_histogram, 0.1),
            # (self._match_orb_features, 0.2),
            (self._match_sift_features, 1*4)
        ]
        
        # 存储每张图片的综合得分
        combined_scores = {}
        
        for method_func, weight in methods:
            try:
                results = method_func(query_img)
                for result in results:
                    if result.image_path not in combined_scores:
                        combined_scores[result.image_path] = 0.0
                    combined_scores[result.image_path] += result.similarity * weight
            except Exception as e:
                print(f"警告: 方法 {method_func.__name__} 失败 - {e}")
        
        # 创建结果列表
        results = [
            MatchResult(
                image_path=path,
                similarity=score,
                method='combined',
                match_details={'weighted_average': score}
            )
            for path, score in combined_scores.items()
        ]
        return results


def demo():
    """演示程序"""
    import os
    
    print("=" * 60)
    print("图片相似度检测演示")
    print("=" * 60)
    
    # 检查是否有测试图片
    print("\n请准备以下文件：")
    print("1. 将数据库图片放在 ./database/ 目录下")
    print("2. 将要查询的图片命名为 query.jpg")
    
    database_dir = './database'
    query_image = './query.jpg'
    
    if not os.path.exists(database_dir):
        print(f"\n错误: 目录 {database_dir} 不存在")
        print("创建示例目录结构...")
        os.makedirs(database_dir, exist_ok=True)
        print(f"请将图片放入 {database_dir} 目录")
        return
    
    # 获取数据库图片
    database_images = []
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp']:
        database_images.extend(Path(database_dir).glob(ext))
    
    if len(database_images) == 0:
        print(f"\n错误: {database_dir} 目录为空")
        return
    
    if not os.path.exists(query_image):
        print(f"\n错误: 查询图片 {query_image} 不存在")
        return
    
    print(f"\n找到 {len(database_images)} 张数据库图片")
    print(f"查询图片: {query_image}")
    
    # 测试不同方法
    methods = [
        (MatchMethod.PHASH, "感知哈希 (最快)"),
        (MatchMethod.HISTOGRAM, "颜色直方图"),
        (MatchMethod.FEATURE_ORB, "ORB特征匹配"),
        (MatchMethod.COMBINED, "组合方法 (推荐)"),
    ]
    
    for method, method_name in methods:
        print(f"\n{'=' * 60}")
        print(f"使用方法: {method_name}")
        print('=' * 60)
        
        try:
            matcher = ImageMatcher(method=method)
            matcher.add_database_images([str(p) for p in database_images])
            
            results = matcher.find_match(query_image, top_k=5)
            
            print(f"\nTop 5 最相似的图片:")
            for i, result in enumerate(results, 1):
                print(f"{i}. {Path(result.image_path).name}")
                print(f"   相似度: {result.similarity:.4f} ({result.similarity*100:.2f}%)")
                if result.match_details:
                    print(f"   详情: {result.match_details}")
            
            # 判断是否找到匹配
            if results[0].similarity > 0.8:
                print(f"\n✓ 找到高度匹配: {Path(results[0].image_path).name}")
            elif results[0].similarity > 0.5:
                print(f"\n~ 找到可能匹配: {Path(results[0].image_path).name}")
            else:
                print(f"\n✗ 未找到明显匹配")
                
        except Exception as e:
            print(f"错误: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    demo()