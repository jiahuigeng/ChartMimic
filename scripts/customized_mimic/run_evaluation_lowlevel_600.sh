# Set the project path
export PROJECT_PATH="/home/a/ChartMimic"

# 默认batch size
BATCH_SIZE=${1:-1}

echo "使用 batch size: ${BATCH_SIZE}"

models=(
  "gpt-4o-mini"
)

for model in "${models[@]}"; do
  echo "运行评估模型: ${model}"
  
  # 运行评估，传递batch size参数
  python -u chart2code/main.py --cfg eval_configs/customized_600/code4evaluation_optimized.yaml --tasks code4evaluation --model "${model}" --batch_size "${BATCH_SIZE}"
  
  echo "模型 ${model} 评估完成"
done