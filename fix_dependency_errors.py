#!/usr/bin/env python3
"""
修复依赖冲突错误的脚本
解决matplotlib, pandas, scipy, seaborn之间的导入冲突
"""

import os
import sys
import subprocess
import json

def check_dependencies():
    """检查关键依赖库的版本"""
    print("=== 检查依赖库版本 ===")
    
    libraries = ['matplotlib', 'pandas', 'scipy', 'seaborn', 'numpy']
    
    for lib in libraries:
        try:
            result = subprocess.run([sys.executable, '-c', f'import {lib}; print({lib}.__version__)'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                print(f"{lib}: {result.stdout.strip()}")
            else:
                print(f"{lib}: 未安装或有问题")
        except Exception as e:
            print(f"{lib}: 检查失败 - {e}")

def fix_import_order():
    """创建修复导入顺序的代码模板"""
    fixed_imports = '''
# 修复导入顺序以避免依赖冲突
import warnings
warnings.filterwarnings('ignore')

# 按正确顺序导入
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
'''
    return fixed_imports

def create_safe_execution_wrapper():
    """创建安全执行包装器"""
    wrapper_code = '''
def safe_execute_plot_code(code_string, output_path):
    """安全执行绘图代码"""
    import sys
    import io
    import contextlib
    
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
                'matplotlib': matplotlib
            }
            
            if sns is not None:
                exec_globals['sns'] = sns
            
            # 执行代码
            exec(code_string, exec_globals)
            
            # 保存图形
            if plt.get_fignums():  # 检查是否有图形
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                plt.close('all')  # 关闭所有图形以释放内存
                return True, "Success"
            else:
                return False, "No figure created"
                
    except Exception as e:
        error_msg = f"Execution error: {str(e)}"
        stderr_content = stderr_buffer.getvalue()
        if stderr_content:
            error_msg += f"\nStderr: {stderr_content}"
        return False, error_msg
    
    finally:
        # 恢复标准输出
        sys.stdout = old_stdout
        sys.stderr = old_stderr
        plt.close('all')  # 确保清理
'''
    return wrapper_code

def create_fixed_code_interpreter():
    """创建修复版本的代码解释器"""
    
    fixed_interpreter = f'''{fix_import_order()}

{create_safe_execution_wrapper()}

def process_single_item(json_line, output_dir):
    """处理单个JSON项目"""
    try:
        data = json.loads(json_line.strip())
        file_path = data['file']
        response = data['response']
        
        # 提取文件名
        filename = os.path.basename(file_path).replace('.pdf', '')
        
        # 解析响应获取代码
        import re
        response_data = json.loads(response)
        content = response_data['choices'][0]['message']['content']
        
        # 提取Python代码块
        code_blocks = re.findall(r'```python\n(.*?)\n```', content, re.DOTALL)
        
        if not code_blocks:
            print(f"未找到Python代码: {{filename}}")
            return False
            
        code = code_blocks[0]
        
        # 移除plt.show()调用
        code = re.sub(r'plt\.show\(\)', '', code)
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存Python文件
        py_file = os.path.join(output_dir, f"{{filename}}.py")
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        # 执行代码生成PDF
        pdf_file = os.path.join(output_dir, f"{{filename}}.pdf")
        success, message = safe_execute_plot_code(code, pdf_file)
        
        if success:
            print(f"✅ 成功生成: {{filename}}.pdf")
            return True
        else:
            print(f"❌ 生成失败: {{filename}} - {{message}}")
            return False
            
    except Exception as e:
        print(f"处理项目时出错: {{e}}")
        import traceback
        traceback.print_exc()
        return False

def main():
    import sys
    if len(sys.argv) != 3:
        print("用法: python fixed_interpreter.py <input_json> <output_dir>")
        return
        
    input_file = sys.argv[1]
    output_dir = sys.argv[2]
    
    print(f"处理文件: {{input_file}}")
    print(f"输出目录: {{output_dir}}")
    
    success_count = 0
    total_count = 0
    
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                total_count += 1
                if process_single_item(line, output_dir):
                    success_count += 1
    
    print(f"\n处理完成: {{success_count}}/{{total_count}} 成功")

if __name__ == "__main__":
    main()
'''
    
    return fixed_interpreter

def main():
    print("ChartMimic 依赖冲突修复工具")
    print("=" * 50)
    
    # 检查依赖
    check_dependencies()
    
    # 创建修复版本的解释器
    fixed_code = create_fixed_code_interpreter()
    
    output_file = '/home/a/ChartMimic/fixed_code_interpreter.py'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(fixed_code)
    
    print(f"\n✅ 已创建修复版本的代码解释器: {output_file}")
    print("\n使用方法:")
    print(f"python {output_file} <input_json_file> <output_directory>")
    print("\n示例:")
    print(f"python {output_file} /home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_debug.json /home/a/ChartMimic/fixed_output")

if __name__ == "__main__":
    main()