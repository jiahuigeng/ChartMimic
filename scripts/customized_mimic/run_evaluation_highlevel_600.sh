export PROJECT_PATH="/home/a/ChartMimic"

models=(
  "gpt-4o-mini"
)

evaluation_dir=${PROJECT_PATH}/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results

python chart2code/main.py --cfg_path eval_configs/customized_generation_600.yaml --tasks gpt4evaluation --evaluation_dir ${evaluation_dir}