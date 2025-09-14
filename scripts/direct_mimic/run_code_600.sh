# Set PROJECT_PATH if not already set
export PROJECT_PATH=${PROJECT_PATH:-/home/a/ChartMimic}

models=(
  "gpt-4o-mini"
)

template_type=direct;agent_type=DirectAgent

for model in "${models[@]}"; do
    python chart2code/utils/post_process/code_checker.py \
    --input_file ${PROJECT_PATH}/results/direct_600/chart2code_${model}_${agent_type}_results.json \
    --template_type ${template_type}
done

for model in "${models[@]}"; do
    python chart2code/utils/post_process/code_interpreter.py \
    --input_file ${PROJECT_PATH}/results/direct_600/chart2code_${model}_${agent_type}_results.json
done