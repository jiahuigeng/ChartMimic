#!/bin/bash

# 高级修复版本的代码执行脚本
# 使用advanced_code_fixer.py替代原来的code_interpreter.py
# 用法: bash run_code_600_advanced.sh [数量]
# 例如: bash run_code_600_advanced.sh 10

export PROJECT_PATH=/home/a/ChartMimic

models=(
  "gpt-4o-mini"
)

template_type=edit;agent_type=EditAgent

# 获取限制数量参数，如果不提供则处理全部
LIMIT=$1

if [ -n "$LIMIT" ]; then
    echo "处理前 $LIMIT 个数据项"
    SUFFIX="_limited_${LIMIT}"
else
    echo "处理全部数据项"
    SUFFIX=""
fi

# 跳过code_checker.py，直接使用高级修复器处理原始JSON文件
for model in "${models[@]}"; do
    input_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results.json"
    
    if [ -n "$LIMIT" ]; then
        # 创建限制版本的JSON文件
        limited_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_limited_${LIMIT}.json"
        echo "创建限制版本文件: $limited_file"
        head -n $LIMIT "$input_file" > "$limited_file"
        input_file="$limited_file"
    fi
    
    echo "⚠️  跳过 code_checker.py，直接使用高级修复器处理"
done

# 第二步：使用高级代码修复器
for model in "${models[@]}"; do
    if [ -n "$LIMIT" ]; then
        input_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_limited_${LIMIT}.json"
        output_dir="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_limited_${LIMIT}_advanced"
    else
        input_file="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results.json"
        output_dir="${PROJECT_PATH}/results/customized_600/chartedit_${model}_${agent_type}_results_advanced"
    fi
    
    echo "运行高级代码修复器..."
    python advanced_code_fixer.py "$input_file" "$output_dir"
    
    if [ $? -eq 0 ]; then
        echo "✅ 高级代码修复器执行成功"
        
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
        echo "❌ 高级代码修复器执行失败"
        exit 1
    fi
done

echo "🎉 处理完成!"
echo "使用了高级代码修复器，解决了常见的API兼容性问题:"
echo "  - violinplot的bw参数修复"
echo "  - 颜色值范围修复"
echo "  - 依赖冲突解决"
echo "  - 更好的错误处理"