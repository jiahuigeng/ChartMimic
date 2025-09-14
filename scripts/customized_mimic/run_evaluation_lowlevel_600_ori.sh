export PROJECT_PATH="/home/a/ChartMimic"

models=(
  "gpt-4o-mini"
)

for model in "${models[@]}"; do
  python chart2code/main.py --cfg eval_configs/customized_600/code4evaluation.yaml --tasks code4evaluation --model "${model}"
done