#!/usr/bin/env python3
"""
高级代码修复器 - 解决依赖冲突和常见API问题
不仅修复导入冲突，还修复常见的matplotlib/seaborn API变更
"""

import os
import sys
import json
import re
import subprocess
from pathlib import Path

# 修复导入顺序以避免依赖冲突
import warnings
warnings.filterwarnings('ignore')

# 基础库导入
import numpy as np
import pandas as pd

# 在导入matplotlib之前设置后端
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt

# 最后导入seaborn
try:
    import seaborn as sns
except ImportError:
    print("Seaborn not available, continuing without it")
    sns = None

# 设置matplotlib参数
plt.rcParams['figure.max_open_warning'] = 0
plt.rcParams['font.family'] = 'DejaVu Sans'

def fix_common_api_issues(code):
    """修复常见的API问题"""
    fixes_applied = []
    
    # 1. 修复violinplot的bw参数 (已弃用，改为bw_method)
    if 'bw=' in code:
        code = re.sub(r'bw=([^,\)]+)', r'bw_method=\1', code)
        fixes_applied.append("修复violinplot的bw参数")
    
    # 2. 修复distplot (已弃用，改为histplot)
    if 'sns.distplot' in code:
        code = re.sub(r'sns\.distplot\(([^,]+)([^)]*)\)', r'sns.histplot(\1, kde=True\2)', code)
        fixes_applied.append("修复sns.distplot为histplot")
    
    # 3. 修复factorplot (已弃用，改为catplot)
    if 'sns.factorplot' in code:
        code = re.sub(r'sns\.factorplot', 'sns.catplot', code)
        fixes_applied.append("修复sns.factorplot为catplot")
    
    # 4. 修复tsplot (已弃用，改为lineplot)
    if 'sns.tsplot' in code:
        code = re.sub(r'sns\.tsplot', 'sns.lineplot', code)
        fixes_applied.append("修复sns.tsplot为lineplot")
    
    # 5. 修复颜色值超出范围问题
    # 查找可能的颜色值问题
    color_pattern = r'color\s*=\s*\[([^\]]+)\]'
    matches = re.findall(color_pattern, code)
    for match in matches:
        # 检查是否有超出0-1范围的值
        values = re.findall(r'\d+\.?\d*', match)
        if any(float(v) > 1.0 for v in values if v):
            # 将颜色值归一化到0-1范围
            normalized_values = [str(min(float(v)/255.0, 1.0)) if float(v) > 1 else v for v in values]
            new_match = ', '.join(normalized_values)
            code = code.replace(f'[{match}]', f'[{new_match}]')
            fixes_applied.append("修复颜色值范围问题")
    
    # 6. 修复数组长度不匹配问题
    # 这个比较复杂，需要在运行时处理
    
    # 7. 修复squarify导入问题
    if 'from squarify import squarify' in code:
        # 修复错误的squarify导入
        code = re.sub(r'from squarify import squarify', 'import squarify', code)
        fixes_applied.append("修复squarify导入方式")
    elif 'squarify.plot' in code and 'import squarify' not in code:
        # 添加缺失的squarify导入
        code = 'import squarify\n' + code
        fixes_applied.append("添加squarify导入")
    
    # 8. 添加错误处理包装
    if 'plt.show()' in code:
        code = re.sub(r'plt\.show\(\)', '', code)
        fixes_applied.append("移除plt.show()调用")
    
    return code, fixes_applied

def safe_execute_plot_code(code_string, output_path):
    """安全执行绘图代码，包含高级错误处理"""
    import sys
    import io
    import contextlib
    import traceback
    
    # 重定向输出以捕获错误
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    
    try:
        # 创建字符串缓冲区
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        
        with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
            # 创建安全的执行环境
            exec_globals = {
                '__builtins__': __builtins__,
                'np': np,
                'pd': pd,
                'plt': plt,
                'matplotlib': matplotlib,
                'warnings': warnings
            }
            
            if sns is not None:
                exec_globals['sns'] = sns
            
            # 预处理代码以修复常见问题
            fixed_code, fixes = fix_common_api_issues(code_string)
            
            if fixes:
                print(f"应用的修复: {', '.join(fixes)}")
            
            # 执行代码
            exec(fixed_code, exec_globals)
            
            # 保存图形
            if plt.get_fignums():  # 检查是否有图形
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                plt.close('all')  # 关闭所有图形以释放内存
                return True, "Success", fixes
            else:
                return False, "No figure created", fixes
                
    except Exception as e:
        error_msg = f"Execution error: {str(e)}"
        stderr_content = stderr_buffer.getvalue()
        if stderr_content:
            error_msg += f"\nStderr: {stderr_content}"
        
        # 尝试更详细的错误分析
        tb = traceback.format_exc()
        if 'violinplot' in tb and 'bw' in tb:
            error_msg += "\n建议: violinplot的bw参数已弃用，请使用bw_method"
        elif 'color' in tb and 'range' in tb:
            error_msg += "\n建议: 检查颜色值是否在0-1范围内"
        elif 'shape' in tb or 'length' in tb:
            error_msg += "\n建议: 检查数组长度是否匹配"
            
        return False, error_msg, []
    
    finally:
        # 恢复标准输出
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        plt.close('all')  # 确保清理

def process_single_item(json_line, output_dir):
    """处理单个JSON项目，包含高级修复"""
    try:
        data = json.loads(json_line.strip())
        file_path = data['file']
        response = data['response']
        
        # 提取文件名
        filename = os.path.basename(file_path).replace('.pdf', '')
        
        # 解析响应获取代码
        response_data = json.loads(response)
        content = response_data['choices'][0]['message']['content']
        
        # 提取Python代码块
        code_blocks = re.findall(r'```python\n(.*?)\n```', content, re.DOTALL)
        
        if not code_blocks:
            print(f"未找到Python代码: {filename}")
            return False
            
        code = code_blocks[0]
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存原始Python文件
        py_file = os.path.join(output_dir, f"{filename}.py")
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        # 执行代码生成PDF
        pdf_file = os.path.join(output_dir, f"{filename}.pdf")
        success, message, fixes = safe_execute_plot_code(code, pdf_file)
        
        if success:
            fix_info = f" (应用修复: {', '.join(fixes)})" if fixes else ""
            print(f"✅ 成功生成: {filename}.pdf{fix_info}")
            return True
        else:
            print(f"❌ 生成失败: {filename} - {message}")
            
            # 保存修复后的代码用于调试
            if fixes:
                fixed_code, _ = fix_common_api_issues(code)
                fixed_py_file = os.path.join(output_dir, f"{filename}_fixed.py")
                with open(fixed_py_file, 'w', encoding='utf-8') as f:
                    f.write(fixed_code)
                print(f"  已保存修复版本: {filename}_fixed.py")
            
            return False
            
    except Exception as e:
        print(f"处理项目时出错: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='高级代码修复器')
    parser.add_argument('input_json', help='输入的JSON文件路径')
    parser.add_argument('output_dir', help='输出目录路径')
    
    args = parser.parse_args()
    
    print(f"处理文件: {args.input_json}")
    print(f"输出目录: {args.output_dir}")
    
    success_count = 0
    total_count = 0
    
    with open(args.input_json, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                total_count += 1
                if process_single_item(line, args.output_dir):
                    success_count += 1
    
    print(f"\n处理完成: {success_count}/{total_count} 成功")
    
    # 统计生成的文件
    pdf_files = list(Path(args.output_dir).glob('*.pdf'))
    py_files = list(Path(args.output_dir).glob('*.py'))
    
    print(f"生成的PDF文件: {len(pdf_files)}")
    print(f"生成的Python文件: {len(py_files)}")

if __name__ == "__main__":
    main()