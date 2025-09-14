#!/usr/bin/env python3
"""
单独调试每个步骤的脚本
用法: 
  python debug_individual_steps.py checker    # 只运行代码检查器
  python debug_individual_steps.py interpreter # 只运行代码解释器
  python debug_individual_steps.py single <filename> # 运行单个文件
"""

import json
import os
import sys
import subprocess
import traceback

def run_code_checker_only():
    """只运行代码检查器"""
    print("=== 只运行代码检查器 ===")
    
    # 创建只包含第一个数据项的JSON
    input_file = '/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results.json'
    debug_file = '/home/a/ChartMimic/results/customized_600/single_item_debug.json'
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            first_line = f.readline()
        
        with open(debug_file, 'w', encoding='utf-8') as f:
            f.write(first_line)
        
        data = json.loads(first_line.strip())
        filename = os.path.basename(data['file'])
        print(f"处理文件: {filename}")
        
        # 运行代码检查器
        cmd = f"python chart2code/utils/post_process/code_checker.py --input_file {debug_file} --template_type edit"
        print(f"执行命令: {cmd}")
        
        # 设置环境变量
        env = os.environ.copy()
        env['PROJECT_PATH'] = '/home/a/ChartMimic'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd='/home/a/ChartMimic', env=env)
        
        print("\n--- 标准输出 ---")
        print(result.stdout)
        
        if result.stderr:
            print("\n--- 错误输出 ---")
            print(result.stderr)
        
        print(f"\n退出码: {result.returncode}")
        
    except Exception as e:
        print(f"执行失败: {e}")
        traceback.print_exc()

def run_code_interpreter_only():
    """只运行代码解释器"""
    print("=== 只运行代码解释器 ===")
    
    # 使用已经存在的调试文件或创建新的
    debug_file = '/home/a/ChartMimic/results/customized_600/single_item_debug.json'
    
    if not os.path.exists(debug_file):
        print("调试文件不存在，先创建...")
        run_code_checker_only()
    
    try:
        # 运行代码解释器
        cmd = f"python chart2code/utils/post_process/code_interpreter.py --input_file {debug_file}"
        print(f"执行命令: {cmd}")
        
        # 设置环境变量
        env = os.environ.copy()
        env['PROJECT_PATH'] = '/home/a/ChartMimic'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd='/home/a/ChartMimic', env=env)
        
        print("\n--- 标准输出 ---")
        print(result.stdout)
        
        if result.stderr:
            print("\n--- 错误输出 ---")
            print(result.stderr)
        
        print(f"\n退出码: {result.returncode}")
        
    except Exception as e:
        print(f"执行失败: {e}")
        traceback.print_exc()

def run_single_file(target_filename):
    """运行指定的单个文件"""
    print(f"=== 处理单个文件: {target_filename} ===")
    
    input_file = '/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results.json'
    debug_file = '/home/a/ChartMimic/results/customized_600/single_file_debug.json'
    
    try:
        # 查找指定文件
        found = False
        with open(input_file, 'r', encoding='utf-8') as f:
            for line in f:
                data = json.loads(line.strip())
                filename = os.path.basename(data['file'])
                if filename == target_filename or target_filename in filename:
                    with open(debug_file, 'w', encoding='utf-8') as debug_f:
                        debug_f.write(line)
                    found = True
                    print(f"找到文件: {filename}")
                    break
        
        if not found:
            print(f"未找到文件: {target_filename}")
            return
        
        # 设置环境变量
        env = os.environ.copy()
        env['PROJECT_PATH'] = '/home/a/ChartMimic'
        
        # 运行两个步骤
        print("\n步骤1: 代码检查器")
        cmd1 = f"python chart2code/utils/post_process/code_checker.py --input_file {debug_file} --template_type edit"
        result1 = subprocess.run(cmd1, shell=True, capture_output=True, text=True, cwd='/home/a/ChartMimic', env=env)
        
        print(result1.stdout)
        if result1.stderr:
            print("错误:", result1.stderr)
        
        if result1.returncode == 0:
            print("\n步骤2: 代码解释器")
            cmd2 = f"python chart2code/utils/post_process/code_interpreter.py --input_file {debug_file}"
            result2 = subprocess.run(cmd2, shell=True, capture_output=True, text=True, cwd='/home/a/ChartMimic', env=env)
            
            print(result2.stdout)
            if result2.stderr:
                print("错误:", result2.stderr)
        
    except Exception as e:
        print(f"执行失败: {e}")
        traceback.print_exc()

def show_available_files():
    """显示可用的文件列表"""
    input_file = '/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results.json'
    
    print("可用的文件列表:")
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            for i, line in enumerate(f, 1):
                if i > 10:  # 只显示前10个
                    print("... (更多文件)")
                    break
                data = json.loads(line.strip())
                filename = os.path.basename(data['file'])
                print(f"  {i}. {filename}")
    except Exception as e:
        print(f"读取文件列表失败: {e}")

def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python debug_individual_steps.py checker      # 只运行代码检查器")
        print("  python debug_individual_steps.py interpreter  # 只运行代码解释器")
        print("  python debug_individual_steps.py single <filename>  # 运行单个文件")
        print("  python debug_individual_steps.py list         # 显示可用文件")
        return
    
    command = sys.argv[1]
    
    if command == "checker":
        run_code_checker_only()
    elif command == "interpreter":
        run_code_interpreter_only()
    elif command == "single":
        if len(sys.argv) < 3:
            print("请指定文件名")
            show_available_files()
            return
        run_single_file(sys.argv[2])
    elif command == "list":
        show_available_files()
    else:
        print(f"未知命令: {command}")

if __name__ == "__main__":
    main()