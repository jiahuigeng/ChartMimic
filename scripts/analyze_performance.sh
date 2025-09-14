#!/bin/bash

# ChartMimic 性能分析脚本
# 用于分析生成代码的性能指标

set -e  # 遇到错误时退出

# 项目根目录
PROJECT_ROOT="/home/a/ChartMimic"

# 默认参数
INPUT_FILE="${PROJECT_ROOT}/results/customized_600/chartedit_gpt-4o-mini_EditAgent_results_code4evaluation.json0"
OUTPUT_DIR="${PROJECT_ROOT}/analysis_results"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
OUTPUT_FILE="${OUTPUT_DIR}/performance_report_${TIMESTAMP}.txt"

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 显示帮助信息
show_help() {
    cat << EOF
ChartMimic 性能分析脚本

用法: $0 [选项]

选项:
  -i, --input FILE        指定输入的评估结果文件 (默认: customized_600结果)
  -o, --output FILE       指定输出报告文件 (默认: analysis_results/performance_report_TIMESTAMP.txt)
  -c, --chart-type        启用按图表类型的详细分析
  -a, --all-files         分析所有可用的评估结果文件
  -h, --help              显示此帮助信息

示例:
  $0                                    # 使用默认设置分析
  $0 -c                                 # 启用图表类型分析
  $0 -i custom_file.json -o report.txt # 指定输入输出文件
  $0 -a                                 # 分析所有评估文件

EOF
}

# 分析单个文件
analyze_single_file() {
    local input_file="$1"
    local output_file="$2"
    local chart_type_flag="$3"
    
    if [[ ! -f "$input_file" ]]; then
        print_error "输入文件不存在: $input_file"
        return 1
    fi
    
    print_info "开始分析文件: $(basename "$input_file")"
    
    # 构建Python命令
    local python_cmd="python3 ${PROJECT_ROOT}/analyze_performance.py -i \"$input_file\" -o \"$output_file\""
    
    if [[ "$chart_type_flag" == "true" ]]; then
        python_cmd="$python_cmd --chart-type-analysis"
    fi
    
    # 执行分析
    if eval "$python_cmd"; then
        print_success "分析完成，报告保存到: $output_file"
        return 0
    else
        print_error "分析失败"
        return 1
    fi
}

# 分析所有文件
analyze_all_files() {
    local chart_type_flag="$1"
    
    print_info "搜索所有评估结果文件..."
    
    # 查找所有code4evaluation文件
    local files=()
    while IFS= read -r -d '' file; do
        files+=("$file")
    done < <(find "${PROJECT_ROOT}/results" -name "*code4evaluation*.json*" -type f -print0)
    
    if [[ ${#files[@]} -eq 0 ]]; then
        print_warning "未找到任何评估结果文件"
        return 1
    fi
    
    print_info "找到 ${#files[@]} 个评估文件"
    
    # 创建汇总输出目录
    local summary_dir="${OUTPUT_DIR}/summary_${TIMESTAMP}"
    mkdir -p "$summary_dir"
    
    # 分析每个文件
    local success_count=0
    for file in "${files[@]}"; do
        local basename=$(basename "$file")
        local output_file="${summary_dir}/${basename}_analysis.txt"
        
        if analyze_single_file "$file" "$output_file" "$chart_type_flag"; then
            ((success_count++))
        fi
    done
    
    print_success "成功分析 $success_count/${#files[@]} 个文件"
    print_info "所有报告保存在: $summary_dir"
}

# 主函数
main() {
    local input_file="$INPUT_FILE"
    local output_file="$OUTPUT_FILE"
    local chart_type_analysis=false
    local analyze_all=false
    
    # 解析命令行参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            -i|--input)
                input_file="$2"
                shift 2
                ;;
            -o|--output)
                output_file="$2"
                shift 2
                ;;
            -c|--chart-type)
                chart_type_analysis=true
                shift
                ;;
            -a|--all-files)
                analyze_all=true
                shift
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            *)
                print_error "未知选项: $1"
                show_help
                exit 1
                ;;
        esac
    done
    
    # 检查Python脚本是否存在
    if [[ ! -f "${PROJECT_ROOT}/analyze_performance.py" ]]; then
        print_error "Python分析脚本不存在: ${PROJECT_ROOT}/analyze_performance.py"
        exit 1
    fi
    
    print_info "ChartMimic 性能分析开始..."
    print_info "时间戳: $TIMESTAMP"
    
    if [[ "$analyze_all" == "true" ]]; then
        analyze_all_files "$chart_type_analysis"
    else
        analyze_single_file "$input_file" "$output_file" "$chart_type_analysis"
    fi
    
    print_success "性能分析完成！"
}

# 运行主函数
main "$@"