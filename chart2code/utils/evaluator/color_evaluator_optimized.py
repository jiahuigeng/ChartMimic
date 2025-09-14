from typing import List, Tuple, Any
from dotenv import load_dotenv
load_dotenv()

import os
import sys
sys.path.insert(0, os.environ["PROJECT_PATH"])

import matplotlib.pyplot as plt
import matplotlib
import eval_configs.global_config as gloabl_config
import gc

import re

from skimage.color import deltaE_cie76
from skimage.color import rgb2lab
import numpy as np
from itertools import permutations
from multiprocessing import Pool, cpu_count
from chart2code.utils.evaluator.color_utils import group_color, calculate_similarity_single

from multiprocessing import Process


def calculate_similarity_for_permutation(args):
    shorter, perm = args
    total_similarity = 0
    for i, color in enumerate(shorter):
        total_similarity += calculate_similarity_single(color, perm[i])
    return total_similarity


class ColorEvaluatorOptimized:
    """优化版本的ColorEvaluator，包含内存管理优化"""

    def __init__(self) -> None:
        self.metrics = {
            "precision": 0,
            "recall": 0,
            "f1": 0
        }

    def __call__(self, generation_code_file, golden_code_file):
        print("generation_code_file", generation_code_file)
        
        self.golden_code_file = golden_code_file

        try:
            generation_colors = self._log_colors(generation_code_file)
            golden_colors = self._log_colors(golden_code_file)
            
            self._calculate_metrics(generation_colors, golden_colors)

            # 清理生成的冗余文件
            redundant_file = os.environ["PROJECT_PATH"] + "/" + os.path.basename(golden_code_file).replace(".py", ".pdf")
            if os.path.exists(redundant_file):
                os.remove(redundant_file)
                
        except Exception as e:
            print(f"Error in ColorEvaluator: {str(e)}")
            # 设置默认指标
            self.metrics = {"precision": 0, "recall": 0, "f1": 0}
        finally:
            # 确保内存清理
            self._cleanup_memory()

    def _log_colors(self, code_file):
        """
        获取代码的颜色对象，优化内存使用
        """
        colors = []
        code_log_texts_file = None
        output_file = None
        
        try:
            with open(code_file, 'r') as f:
                lines = f.readlines()
            code = ''.join(lines)

            prefix = self._get_prefix()
            output_file = code_file.replace(".py", "_log_colors.txt")
            suffix = self._get_suffix(output_file)
            code = prefix + code + suffix

            code_log_texts_file = code_file.replace(".py", "_log_colors.py")
            with open(code_log_texts_file, 'w') as f:
                f.write(code)
            
            # 执行代码并捕获可能的错误
            exit_code = os.system(f"python3 {code_log_texts_file} 2>/dev/null")
            
            if os.path.exists(output_file):
                with open(output_file, 'r') as f:
                    colors_str = f.read()
                    if colors_str.strip():
                        colors = eval(colors_str)
                os.remove(output_file)
            else:
                colors = []
                
        except Exception as e:
            print(f"Error in _log_colors for {code_file}: {str(e)}")
            colors = []
        finally:
            # 清理临时文件
            if code_log_texts_file and os.path.exists(code_log_texts_file):
                os.remove(code_log_texts_file)
            if output_file and os.path.exists(output_file):
                os.remove(output_file)
            
            # 清理matplotlib内存
            self._cleanup_matplotlib_memory()
        
        return colors

    def _calculate_metrics(self, generation_colors: List[Tuple], golden_colors: List[Tuple]):
        generation_colors = list(generation_colors)
        golden_colors = list(golden_colors)
        
        try:
            if len(generation_colors) == 0 and len(golden_colors) == 0:
                self.metrics = {"precision": 1.0, "recall": 1.0, "f1": 1.0}
                return
            elif len(generation_colors) == 0 or len(golden_colors) == 0:
                self.metrics = {"precision": 0, "recall": 0, "f1": 0}
                return

            # 分组颜色以优化计算
            generation_colors_grouped = group_color(generation_colors)
            golden_colors_grouped = group_color(golden_colors)

            # 计算精确度
            if len(generation_colors_grouped) <= len(golden_colors_grouped):
                shorter = generation_colors_grouped
                longer = golden_colors_grouped
            else:
                shorter = golden_colors_grouped
                longer = generation_colors_grouped

            # 优化排列计算，限制最大排列数以避免内存爆炸
            max_permutations = min(5000, len(list(permutations(longer, len(shorter)))))
            
            if len(shorter) > 8:  # 如果排列数太大，使用近似算法
                best_similarity = self._approximate_best_match(shorter, longer)
            else:
                # 使用多进程计算最佳匹配
                with Pool(processes=min(cpu_count(), 4)) as pool:
                    perms = list(permutations(longer, len(shorter)))[:max_permutations]
                    args = [(shorter, perm) for perm in perms]
                    similarities = pool.map(calculate_similarity_for_permutation, args)
                    best_similarity = max(similarities) if similarities else 0

            precision = best_similarity / len(shorter) if len(shorter) > 0 else 0

            # 计算召回率
            if len(golden_colors_grouped) <= len(generation_colors_grouped):
                shorter = golden_colors_grouped
                longer = generation_colors_grouped
            else:
                shorter = generation_colors_grouped
                longer = golden_colors_grouped

            if len(shorter) > 8:  # 如果排列数太大，使用近似算法
                best_similarity = self._approximate_best_match(shorter, longer)
            else:
                with Pool(processes=min(cpu_count(), 4)) as pool:
                    perms = list(permutations(longer, len(shorter)))[:max_permutations]
                    args = [(shorter, perm) for perm in perms]
                    similarities = pool.map(calculate_similarity_for_permutation, args)
                    best_similarity = max(similarities) if similarities else 0

            recall = best_similarity / len(shorter) if len(shorter) > 0 else 0

            # 计算F1分数
            if precision + recall > 0:
                f1 = 2 * precision * recall / (precision + recall)
            else:
                f1 = 0

            self.metrics = {
                "precision": precision,
                "recall": recall,
                "f1": f1
            }
            
        except Exception as e:
            print(f"Error in _calculate_metrics: {str(e)}")
            self.metrics = {"precision": 0, "recall": 0, "f1": 0}
        finally:
            # 清理内存
            gc.collect()

    def _approximate_best_match(self, shorter, longer):
        """当排列数过大时使用的近似匹配算法"""
        best_similarity = 0
        
        # 使用贪心算法找到近似最佳匹配
        used_indices = set()
        total_similarity = 0
        
        for color1 in shorter:
            best_match_similarity = 0
            best_match_idx = -1
            
            for idx, color2 in enumerate(longer):
                if idx not in used_indices:
                    similarity = calculate_similarity_single(color1, color2)
                    if similarity > best_match_similarity:
                        best_match_similarity = similarity
                        best_match_idx = idx
            
            if best_match_idx != -1:
                used_indices.add(best_match_idx)
                total_similarity += best_match_similarity
        
        return total_similarity

    def _cleanup_memory(self):
        """清理内存"""
        self._cleanup_matplotlib_memory()
        gc.collect()

    def _cleanup_matplotlib_memory(self):
        """清理matplotlib相关内存"""
        # 关闭所有图形
        plt.close('all')
        
        # 清理图形状态
        plt.clf()
        plt.cla()
        
        # 清理matplotlib缓存
        if hasattr(matplotlib, 'font_manager'):
            try:
                matplotlib.font_manager._rebuild()
            except:
                pass
        
        # 清理numpy数组缓存
        if hasattr(np, 'core') and hasattr(np.core, '_multiarray_umath'):
            try:
                np.core._multiarray_umath._reload_guard = False
            except:
                pass

    def _get_prefix(self):
        return '''
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle
from matplotlib.patches import FancyBboxPatch
from matplotlib.patches import Circle
from matplotlib.patches import Ellipse
from matplotlib.patches import Wedge
from matplotlib.patches import Arrow
from matplotlib.patches import FancyArrowPatch
from matplotlib.patches import ConnectionPatch
from matplotlib.patches import Arc
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from matplotlib.patches import RegularPolygon
from matplotlib.patches import Annulus
from matplotlib.patches import Sector
from matplotlib.patches import BoxStyle
from matplotlib.patches import FancyBboxPatch
from matplotlib.patches import Shadow
from matplotlib.patches import StepPatch
from matplotlib.patches import Histogram2D
from matplotlib.patches import QuadMesh
from matplotlib.patches import PolyCollection
from matplotlib.patches import LineCollection
from matplotlib.patches import BrokenBarHCollection
from matplotlib.patches import EventCollection
from matplotlib.patches import CircleCollection
from matplotlib.patches import EllipseCollection
from matplotlib.patches import PatchCollection
from matplotlib.patches import RegularPolyCollection
from matplotlib.patches import StarPolygonCollection
from matplotlib.patches import AsteriskPolygonCollection
from matplotlib.patches import TriCollection
from matplotlib.patches import QuadCollection
from matplotlib.patches import PolyQuadMesh
from matplotlib.patches import Histogram2D
from matplotlib.patches import QuadMesh
from matplotlib.patches import PolyCollection
from matplotlib.patches import LineCollection
from matplotlib.patches import BrokenBarHCollection
from matplotlib.patches import EventCollection
from matplotlib.patches import CircleCollection
from matplotlib.patches import EllipseCollection
from matplotlib.patches import PatchCollection
from matplotlib.patches import RegularPolyCollection
from matplotlib.patches import StarPolygonCollection
from matplotlib.patches import AsteriskPolygonCollection
from matplotlib.patches import TriCollection
from matplotlib.patches import QuadCollection
from matplotlib.patches import PolyQuadMesh
import seaborn as sns
import squarify
import warnings
warnings.filterwarnings("ignore")

# 颜色记录列表
color_log = []

# 包装matplotlib的颜色相关函数
original_plot = plt.plot
original_scatter = plt.scatter
original_bar = plt.bar
original_barh = plt.barh
original_hist = plt.hist
original_pie = plt.pie
original_fill_between = plt.fill_between
original_fill_betweenx = plt.fill_betweenx
original_stackplot = plt.stackplot
original_stem = plt.stem
original_step = plt.step
original_errorbar = plt.errorbar
original_boxplot = plt.boxplot
original_violinplot = plt.violinplot
original_contour = plt.contour
original_contourf = plt.contourf
original_imshow = plt.imshow
original_pcolor = plt.pcolor
original_pcolormesh = plt.pcolormesh
original_quiver = plt.quiver
original_streamplot = plt.streamplot

def log_color(func_name, color_param, color_value):
    if color_value is not None:
        color_log.append(f"{func_name}--{color_value}")

def wrapped_plot(*args, **kwargs):
    if 'color' in kwargs:
        log_color('plot', 'color', kwargs['color'])
    elif 'c' in kwargs:
        log_color('plot', 'c', kwargs['c'])
    return original_plot(*args, **kwargs)

def wrapped_scatter(*args, **kwargs):
    if 'color' in kwargs:
        log_color('scatter', 'color', kwargs['color'])
    elif 'c' in kwargs:
        log_color('scatter', 'c', kwargs['c'])
    return original_scatter(*args, **kwargs)

def wrapped_bar(*args, **kwargs):
    if 'color' in kwargs:
        log_color('bar', 'color', kwargs['color'])
    return original_bar(*args, **kwargs)

def wrapped_barh(*args, **kwargs):
    if 'color' in kwargs:
        log_color('barh', 'color', kwargs['color'])
    return original_barh(*args, **kwargs)

def wrapped_hist(*args, **kwargs):
    if 'color' in kwargs:
        log_color('hist', 'color', kwargs['color'])
    return original_hist(*args, **kwargs)

def wrapped_pie(*args, **kwargs):
    if 'colors' in kwargs:
        for color in kwargs['colors']:
            log_color('pie', 'colors', color)
    return original_pie(*args, **kwargs)

# 替换matplotlib函数
plt.plot = wrapped_plot
plt.scatter = wrapped_scatter
plt.bar = wrapped_bar
plt.barh = wrapped_barh
plt.hist = wrapped_hist
plt.pie = wrapped_pie

'''

    def _get_suffix(self, output_file):
        return f'''

# 保存颜色日志
with open("{output_file}", "w") as f:
    f.write(str(color_log))

# 清理matplotlib内存
plt.close('all')
plt.clf()
plt.cla()
'''


if __name__ == "__main__":
    import sys
    
    # 测试代码
    evaluator = ColorEvaluatorOptimized()
    
    golden_code_dir = f"{os.environ['PROJECT_PATH']}/dataset/ori_500/"
    generation_code_dir = f"{os.environ['PROJECT_PATH']}/results/chart2code_Phi-3-vision-128k-instruct_DirectAgent_results/direct/"
    
    golden_code_files = [f for f in os.listdir(golden_code_dir) if f.endswith(".py")]
    
    def _multi_process_run(rank, data, num_processes):
        sub_index = [_ for _ in range(len(data))][
            rank :: num_processes
        ]
        for i in range(len(sub_index)):
            evaluator(generation_code_dir + data[sub_index[i]], golden_code_dir + data[sub_index[i]])
    
    evaluator = ColorEvaluatorOptimized()
    processes = []
    num_processes = 4  # 减少进程数以节省内存
    for rank in range(num_processes):
        p = Process(target=_multi_process_run, args=(rank, golden_code_files, num_processes))
        p.start()
        processes.append(p)
    for p in processes:
        p.join()