#!/bin/bash

# 代码执行脚本，支持限制数量功能
# 用法: bash run_code_600.sh [数量]
# 例如: bash run_code_600.sh 10

export PROJECT_PATH=/home/a/ChartMimic

models=(
  "gpt-4o-mini"
)

template_type=edit;agent_type=EditAgent

# 获取限制数量参数，如果不提供则处理全部
LIMIT=$1

if [ -n "$LIMIT" ]; then
    echo "处理前 $LIMIT 个数据项"
else
    echo "处理全部数据项"
fi

# 第一步：使用fixed_code_interpreter.py处理JSON文件
for model in "${models[@]}"; do
    input_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results.json"
    
    if [ -n "$LIMIT" ]; then
        # 创建限制版本的JSON文件
        limited_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_temp.json"
        echo "创建限制版本文件: $limited_file"
        head -n $LIMIT "$input_file" > "$limited_file"
        input_file="$limited_file"
    fi
    
    # 输出目录不带任何后缀
    output_dir="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results"
    
    echo "第一步：运行fixed_code_interpreter.py..."
    python fixed_code_interpreter.py "$input_file" "$output_dir"
    
    if [ $? -eq 0 ]; then
        echo "✅ fixed_code_interpreter.py执行成功"
    else
        echo "❌ fixed_code_interpreter.py执行失败，继续下一步"
    fi
    
    # 清理临时文件
    if [ -n "$LIMIT" ] && [ -f "$limited_file" ]; then
        rm "$limited_file"
    fi
done

# 第二步：使用advanced_code_fixer.py进行高级修复
for model in "${models[@]}"; do
    input_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results.json"
    
    if [ -n "$LIMIT" ]; then
        # 重新创建限制版本的JSON文件
        limited_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_temp.json"
        head -n $LIMIT "$input_file" > "$limited_file"
        input_file="$limited_file"
    fi
    
    # 输出目录不带任何后缀
    output_dir="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results"
    
    echo "第二步：运行advanced_code_fixer.py..."
    python advanced_code_fixer.py "$input_file" "$output_dir"
    
    if [ $? -eq 0 ]; then
        echo "✅ advanced_code_fixer.py执行成功"
        
        # 显示生成的文件统计
        if [ -d "$output_dir" ]; then
            echo "生成的文件统计:"
            pdf_count=$(find "$output_dir" -name '*.pdf' | wc -l)
            py_count=$(find "$output_dir" -name '*.py' | wc -l)
            echo "  PDF文件: $pdf_count"
            echo "  Python文件: $py_count"
            
            # 显示前几个生成的PDF文件
            echo "生成的PDF文件示例:"
            find "$output_dir" -name '*.pdf' | head -5 | while read file; do
                echo "  - $(basename "$file")"
            done
            
            echo "输出目录: $output_dir"
        fi
    else
        echo "❌ advanced_code_fixer.py执行失败"
        exit 1
    fi
    
    # 清理临时文件
    if [ -n "$LIMIT" ] && [ -f "$limited_file" ]; then
        rm "$limited_file"
    fi
done

echo "🎉 处理完成!"
echo "执行了两个步骤:"
echo "  1. fixed_code_interpreter.py - 基础代码解释执行"
echo "  2. advanced_code_fixer.py - 高级错误修复和优化"