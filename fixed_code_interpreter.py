
# 修复导入顺序以避免依赖冲突
import warnings
warnings.filterwarnings('ignore')

# 基础库导入
import json
import os
import sys

# 按正确顺序导入
import numpy as np
import pandas as pd

# 在导入matplotlib之前设置后端
import matplotlib
# 默认使用非交互式后端，可在运行时动态更改
# matplotlib.use('Agg')  # 后端将在main函数中根据参数设置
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



def safe_execute_plot_code(code_string, output_path):
    """安全执行绘图代码"""
    import sys
    import io
    import contextlib
    
    # 检查matplotlib后端
    current_backend = matplotlib.get_backend()
    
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
            
            # 检查是否有图形
            fig_nums = plt.get_fignums()
            
            if fig_nums:  # 检查是否有图形
                # 先保存图形，再处理显示
                plt.savefig(output_path, dpi=300, bbox_inches='tight')
                success = True
                message = "Success"
            else:
                success = False
                message = "No figure created"
            
            # 关闭所有图形以释放内存
            plt.close('all')
            return success, message
                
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


def process_single_item(json_line, output_dir, show_display=False):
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
            print(f"未找到Python代码: {filename}")
            return False
            
        code = code_blocks[0]
        
        # 根据参数决定是否移除plt.show()调用
        if not show_display:
            code = re.sub(r'plt\.show\(\)', '', code)
        else:
            # 如果需要显示，确保有plt.show()调用
            if 'plt.show()' not in code:
                code += '\nplt.show()'
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 保存Python文件
        py_file = os.path.join(output_dir, f"{filename}.py")
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        # 执行代码生成PDF
        pdf_file = os.path.join(output_dir, f"{filename}.pdf")
        success, message = safe_execute_plot_code(code, pdf_file)
        
        if success:
            print(f"✅ 成功生成: {filename}.pdf")
            return True
        else:
            print(f"❌ 生成失败: {filename} - {message}")
            return False
            
    except Exception as e:
        print(f"处理项目时出错: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    import sys
    import argparse
    
    parser = argparse.ArgumentParser(description='Fixed Code Interpreter')
    parser.add_argument('input_file', help='Input JSON file')
    parser.add_argument('output_dir', help='Output directory')
    parser.add_argument('--display', action='store_true', help='Display generated plots')
    
    # 兼容旧的命令行格式
    if len(sys.argv) >= 3 and not sys.argv[1].startswith('-'):
        if len(sys.argv) == 3:
            args = argparse.Namespace()
            args.input_file = sys.argv[1]
            args.output_dir = sys.argv[2]
            args.display = False
        else:
            args = parser.parse_args()
    else:
        args = parser.parse_args()
        
    input_file = args.input_file
    output_dir = args.output_dir
    show_display = args.display
    
    # 根据show_display参数设置matplotlib后端
    if show_display:
        try:
            matplotlib.use('TkAgg')  # 使用交互式后端
            print("启用图片显示模式")
        except ImportError:
            print("警告: 无法启用交互式显示，将继续使用非交互式模式")
            matplotlib.use('Agg')  # 回退到非交互式后端
            show_display = False
    else:
        matplotlib.use('Agg')  # 使用非交互式后端
        print("使用非交互式模式（不显示图片）")
    
    print(f"处理文件: {input_file}")
    print(f"输出目录: {output_dir}")
    
    success_count = 0
    total_count = 0
    
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                total_count += 1
                if process_single_item(line, output_dir, show_display):
                    success_count += 1
    
    print(f"\n处理完成: {success_count}/{total_count} 成功")

if __name__ == "__main__":
    main()
