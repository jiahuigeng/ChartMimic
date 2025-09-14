#!/usr/bin/env python3
"""
分析ChartMimic生成代码的性能指标
"""

import json
import os
import pandas as pd
import numpy as np
from pathlib import Path
import argparse

def load_evaluation_data(file_path):
    """
    加载评估数据文件
    """
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data.append(json.loads(line.strip()))
    return data

def analyze_metrics(data):
    """
    分析性能指标
    """
    metrics_types = ['text_metrics', 'chart_type_metrics', 'layout_metrics', 'color_metrics']
    results = {}
    
    for metric_type in metrics_types:
        precision_scores = []
        recall_scores = []
        f1_scores = []
        
        for item in data:
            if metric_type in item:
                precision_scores.append(item[metric_type]['precision'])
                recall_scores.append(item[metric_type]['recall'])
                f1_scores.append(item[metric_type]['f1'])
        
        results[metric_type] = {
            'precision': {
                'mean': np.mean(precision_scores),
                'std': np.std(precision_scores),
                'min': np.min(precision_scores),
                'max': np.max(precision_scores),
                'median': np.median(precision_scores)
            },
            'recall': {
                'mean': np.mean(recall_scores),
                'std': np.std(recall_scores),
                'min': np.min(recall_scores),
                'max': np.max(recall_scores),
                'median': np.median(recall_scores)
            },
            'f1': {
                'mean': np.mean(f1_scores),
                'std': np.std(f1_scores),
                'min': np.min(f1_scores),
                'max': np.max(f1_scores),
                'median': np.median(f1_scores)
            },
            'perfect_scores': sum(1 for score in f1_scores if score == 1.0),
            'zero_scores': sum(1 for score in f1_scores if score == 0.0),
            'total_samples': len(f1_scores)
        }
    
    return results

def print_analysis_report(results):
    """
    打印分析报告
    """
    print("\n" + "="*80)
    print("ChartMimic 生成代码性能分析报告")
    print("="*80)
    
    for metric_type, metrics in results.items():
        print(f"\n📊 {metric_type.upper()}:")
        print("-" * 50)
        
        for score_type in ['precision', 'recall', 'f1']:
            stats = metrics[score_type]
            print(f"  {score_type.capitalize()}:")
            print(f"    平均值: {stats['mean']:.4f} (±{stats['std']:.4f})")
            print(f"    中位数: {stats['median']:.4f}")
            print(f"    范围: [{stats['min']:.4f}, {stats['max']:.4f}]")
        
        print(f"  样本统计:")
        print(f"    总样本数: {metrics['total_samples']}")
        print(f"    完美分数 (1.0): {metrics['perfect_scores']} ({metrics['perfect_scores']/metrics['total_samples']*100:.1f}%)")
        print(f"    零分 (0.0): {metrics['zero_scores']} ({metrics['zero_scores']/metrics['total_samples']*100:.1f}%)")

def save_detailed_report(results, output_file):
    """
    保存详细报告到文件
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("ChartMimic 生成代码性能分析详细报告\n")
        f.write("="*80 + "\n\n")
        
        for metric_type, metrics in results.items():
            f.write(f"{metric_type.upper()}:\n")
            f.write("-" * 50 + "\n")
            
            for score_type in ['precision', 'recall', 'f1']:
                stats = metrics[score_type]
                f.write(f"  {score_type.capitalize()}:\n")
                f.write(f"    平均值: {stats['mean']:.6f}\n")
                f.write(f"    标准差: {stats['std']:.6f}\n")
                f.write(f"    中位数: {stats['median']:.6f}\n")
                f.write(f"    最小值: {stats['min']:.6f}\n")
                f.write(f"    最大值: {stats['max']:.6f}\n")
            
            f.write(f"  样本统计:\n")
            f.write(f"    总样本数: {metrics['total_samples']}\n")
            f.write(f"    完美分数 (1.0): {metrics['perfect_scores']}\n")
            f.write(f"    零分 (0.0): {metrics['zero_scores']}\n")
            f.write("\n")

def analyze_performance_by_chart_type(data):
    """
    按图表类型分析性能
    """
    chart_type_performance = {}
    
    for item in data:
        # 从文件路径提取图表类型
        original_path = item['orginial']
        filename = os.path.basename(original_path)
        chart_type = filename.split('_')[0]  # 假设文件名格式为 charttype_number.py
        
        if chart_type not in chart_type_performance:
            chart_type_performance[chart_type] = []
        
        # 计算综合F1分数
        f1_scores = []
        for metric_type in ['text_metrics', 'chart_type_metrics', 'layout_metrics', 'color_metrics']:
            if metric_type in item:
                f1_scores.append(item[metric_type]['f1'])
        
        overall_f1 = np.mean(f1_scores) if f1_scores else 0
        chart_type_performance[chart_type].append(overall_f1)
    
    # 计算每种图表类型的平均性能
    chart_type_summary = {}
    for chart_type, scores in chart_type_performance.items():
        chart_type_summary[chart_type] = {
            'mean_f1': np.mean(scores),
            'std_f1': np.std(scores),
            'count': len(scores)
        }
    
    return chart_type_summary

def main():
    parser = argparse.ArgumentParser(description='分析ChartMimic生成代码的性能指标')
    parser.add_argument('--input', '-i', 
                       default='/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_code4evaluation.json0',
                       help='评估结果文件路径')
    parser.add_argument('--output', '-o', 
                       default='/home/a/ChartMimic/performance_analysis_report.txt',
                       help='输出报告文件路径')
    parser.add_argument('--chart-type-analysis', action='store_true',
                       help='是否进行按图表类型的分析')
    
    args = parser.parse_args()
    
    # 检查输入文件是否存在
    if not os.path.exists(args.input):
        print(f"错误: 找不到输入文件 {args.input}")
        return
    
    print(f"正在分析文件: {args.input}")
    
    # 加载数据
    data = load_evaluation_data(args.input)
    print(f"加载了 {len(data)} 个评估样本")
    
    # 分析指标
    results = analyze_metrics(data)
    
    # 打印报告
    print_analysis_report(results)
    
    # 保存详细报告
    save_detailed_report(results, args.output)
    print(f"\n详细报告已保存到: {args.output}")
    
    # 按图表类型分析
    if args.chart_type_analysis:
        print("\n" + "="*80)
        print("按图表类型的性能分析")
        print("="*80)
        
        chart_type_summary = analyze_performance_by_chart_type(data)
        
        # 按平均F1分数排序
        sorted_chart_types = sorted(chart_type_summary.items(), 
                                  key=lambda x: x[1]['mean_f1'], reverse=True)
        
        for chart_type, stats in sorted_chart_types:
            print(f"\n📈 {chart_type}:")
            print(f"  平均F1分数: {stats['mean_f1']:.4f} (±{stats['std_f1']:.4f})")
            print(f"  样本数量: {stats['count']}")

if __name__ == '__main__':
    main()