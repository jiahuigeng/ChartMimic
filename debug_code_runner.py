#!/usr/bin/env python3
"""
调试版本的代码运行器 - 只处理前两个数据项
用法: python debug_code_runner.py
"""

import json
import os
import sys
import subprocess
import traceback

def run_single_command(cmd, description):
    """运行单个命令并捕获错误"""
    print(f"\n{'='*60}")
    print(f"正在执行: {description}")
    print(f"命令: {cmd}")
    print(f"{'='*60}")
    
    try:
        # 设置环境变量
        env = os.environ.copy()
        env['PROJECT_PATH'] = '/home/a/ChartMimic'
        
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd='/home/a/ChartMimic', env=env)
        
        if result.stdout:
            print("标准输出:")
            print(result.stdout)
            
        if result.stderr:
            print("错误输出:")
            print(result.stderr)
            
        if result.returncode != 0:
            print(f"命令执行失败，退出码: {result.returncode}")
            return False
        else:
            print("命令执行成功!")
            return True
            
    except Exception as e:
        print(f"执行命令时发生异常: {e}")
        traceback.print_exc()
        return False

def create_limited_json():
    """创建只包含前两个数据项的JSON文件"""
    input_file = '/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results.json'
    output_file = '/home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_debug.json'
    
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 只取前两行
        limited_lines = lines[:2]
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.writelines(limited_lines)
            
        print(f"已创建调试用的JSON文件: {output_file}")
        print(f"包含 {len(limited_lines)} 个数据项")
        
        # 显示将要处理的文件
        for i, line in enumerate(limited_lines, 1):
            data = json.loads(line.strip())
            filename = os.path.basename(data['file'])
            print(f"  {i}. {filename}")
            
        return output_file
        
    except Exception as e:
        print(f"创建调试JSON文件时出错: {e}")
        traceback.print_exc()
        return None

def main():
    print("ChartMimic 代码执行调试器")
    print("只处理前两个数据项以便调试")
    
    # 创建限制版本的JSON文件
    debug_json = create_limited_json()
    if not debug_json:
        return
    
    # 步骤1: 运行 code_checker.py
    cmd1 = f"python chart2code/utils/post_process/code_checker.py --input_file {debug_json} --template_type edit"
    success1 = run_single_command(cmd1, "代码检查器 (code_checker.py)")
    
    if not success1:
        print("\n❌ 代码检查步骤失败，停止执行")
        return
    
    # 步骤2: 运行 code_interpreter.py
    cmd2 = f"python chart2code/utils/post_process/code_interpreter.py --input_file {debug_json}"
    success2 = run_single_command(cmd2, "代码解释器 (code_interpreter.py)")
    
    if success2:
        print("\n✅ 所有步骤执行成功!")
        print("\n生成的文件应该在以下位置:")
        print("- Python代码: /home/a/ChartMimic/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_debug/edit/")
        print("- PDF文件: 同一目录下")
    else:
        print("\n❌ 代码解释步骤失败")

if __name__ == "__main__":
    main()