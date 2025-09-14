import json
import pandas as pd

# 读取评估结果文件
data = []
with open('/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_code4evaluation.json0', 'r') as f:
    for line in f:
        if line.strip():  # 跳过空行
            data.append(json.loads(line))

df = pd.DataFrame(data)
print('总共评估文件数:', len(df))
print('\n各类metrics的平均值:')

# 计算各类metrics的平均值
for metric_type in ['text_metrics', 'chart_type_metrics', 'layout_metrics', 'color_metrics']:
    print(f'\n{metric_type}:')
    for measure in ['precision', 'recall', 'f1']:
        values = [item[measure] for item in df[metric_type]]
        avg = sum(values) / len(values)
        print(f'  {measure}: {avg:.4f}')

# 显示一些统计信息
print('\n\n=== 详细统计 ===')
for metric_type in ['text_metrics', 'chart_type_metrics', 'layout_metrics', 'color_metrics']:
    print(f'\n{metric_type}:')
    for measure in ['precision', 'recall', 'f1']:
        values = [item[measure] for item in df[metric_type]]
        print(f'  {measure}:')
        print(f'    平均值: {sum(values) / len(values):.4f}')
        print(f'    最大值: {max(values):.4f}')
        print(f'    最小值: {min(values):.4f}')
        print(f'    完美分数(1.0)的数量: {sum(1 for v in values if v == 1.0)}')
        print(f'    零分(0.0)的数量: {sum(1 for v in values if v == 0.0)}')