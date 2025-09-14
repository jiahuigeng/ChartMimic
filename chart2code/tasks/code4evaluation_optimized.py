import os
from llm import load_llm
from agents import load_agent
from data.data_utils import Chart2CodeDataset, GPT4EvaluationDataset, Code4EvaluationDataset
from tasks.base_task import BaseTask
from common.registry import registry
from utils.logging.logger import TaskLogger
from utils.logging.agent_logger import AgentLogger
import time
from multiprocessing import Process
from tqdm import tqdm
import json
import pandas as pd
import gc
import matplotlib.pyplot as plt
import matplotlib

from utils.evaluator.text_evaluator import TextEvaluator
from utils.evaluator.chart_type_evaluator import ChartTypeEvaluator
from utils.evaluator.legend_evaluator import LegendEvaluator
from utils.evaluator.grid_evaluator import GridEvaluator
from utils.evaluator.color_evaluator import ColorEvaluator
from utils.evaluator.layout_evaluator import LayoutEvaluator

logger = AgentLogger(__name__)


@registry.register_task("code4evaluation_optimized")
class Code4EvaluationOptimized(BaseTask):
    def __init__(
        self,
        run_config=None,
        llm_config=None,
        agent_config=None,
    ):
        self.run_config = run_config
        self.agent_config = agent_config
        self.llm_config = llm_config
        self.results_file = self.run_config["generated_dataset_dir"] + "_code4evaluation.json"
        
        # 分批处理配置
        self.batch_size = self.run_config.get("batch_size", 50)  # 默认每批50个项目
        self.memory_cleanup_interval = self.run_config.get("memory_cleanup_interval", 10)  # 每10个项目清理一次内存
        
        print(f"Results file: {self.results_file}")
        print(f"Batch size: {self.batch_size}")
        print(f"Memory cleanup interval: {self.memory_cleanup_interval}")

    def _load_dataset(
        self, dataset_name, original_dataset_dir, generated_dataset_dir, template_type
    ):
        return Code4EvaluationDataset(
            dataset_name, original_dataset_dir, generated_dataset_dir, template_type
        )

    def run(self):
        """优化的运行方法，实现分批处理"""
        self.dataset = self._load_dataset(
            self.run_config["name"],
            self.run_config["original_dataset_dir"],
            self.run_config["generated_dataset_dir"],
            self.run_config["template_type"],
        )
        
        total_items = len(self.dataset)
        print(f"Total dataset length: {total_items}")
        
        # 计算批次数量
        num_batches = (total_items + self.batch_size - 1) // self.batch_size
        print(f"Processing in {num_batches} batches of size {self.batch_size}")
        
        # 分批处理
        for batch_idx in range(num_batches):
            start_idx = batch_idx * self.batch_size
            end_idx = min((batch_idx + 1) * self.batch_size, total_items)
            
            print(f"\nProcessing batch {batch_idx + 1}/{num_batches} (items {start_idx}-{end_idx-1})")
            
            # 为当前批次创建子数据集
            batch_dataset = [self.dataset[i] for i in range(start_idx, end_idx)]
            
            # 处理当前批次
            self._process_batch(batch_idx, batch_dataset)
            
            # 批次间内存清理
            self._cleanup_memory()
            
            print(f"Completed batch {batch_idx + 1}/{num_batches}")
        
        # 合并所有批次结果
        self._merge_batch_results(num_batches)
        print("All batches completed and results merged.")

    def _process_batch(self, batch_idx, batch_dataset):
        """处理单个批次"""
        batch_results_file = f"{self.results_file}_batch_{batch_idx}"
        
        processes = []
        for rank in range(self.run_config["num_processes"]):
            p = Process(target=self._multi_process_run_batch, 
                       args=(rank, batch_dataset, batch_results_file))
            p.start()
            processes.append(p)
        
        for p in processes:
            p.join()
        
        # 合并当前批次的进程结果
        self._merge_process_results(batch_results_file)

    def _multi_process_run_batch(self, rank, batch_dataset, batch_results_file):
        """优化的多进程运行方法"""
        sub_index = [_ for _ in range(len(batch_dataset))][
            rank :: self.run_config["num_processes"]
        ]
        
        # 初始化评估器
        text_evaluator = TextEvaluator(use_position=False, use_axs=False)
        chart_type_evaluator = ChartTypeEvaluator()
        legend_evaluator = LegendEvaluator(use_position=True)
        grid_evaluator = GridEvaluator()
        color_evaluator = ColorEvaluator()
        layout_evaluator = LayoutEvaluator()

        process_results_file = f"{batch_results_file}_{rank}"
        
        for i in tqdm(range(len(sub_index)), disable=rank != 0, 
                     desc=f"Process {rank}"):
            try:
                original_py_file = batch_dataset[sub_index[i]]["file"]
                generated_py_file = original_py_file.replace(
                    self.run_config["original_dataset_dir"],
                    self.run_config["generated_dataset_dir"]
                    + "/"
                    + self.run_config["template_type"],
                )

                # 执行评估
                text_evaluator(
                    generation_code_file=generated_py_file,
                    golden_code_file=original_py_file
                )

                chart_type_evaluator(
                    generation_code_file=generated_py_file,
                    golden_code_file=original_py_file
                )

                color_evaluator(
                    generation_code_file=generated_py_file,
                    golden_code_file=original_py_file
                )

                layout_evaluator(
                    generation_code_file=generated_py_file,
                    golden_code_file=original_py_file
                )

                # 保存结果
                with open(process_results_file, "a", encoding="utf-8") as f:
                    json_str = json.dumps(
                        {
                            "orginial": batch_dataset[sub_index[i]]["file"],
                            "generated": generated_py_file,
                            "text_metrics": text_evaluator.metrics,
                            "chart_type_metrics": chart_type_evaluator.metrics,
                            "layout_metrics": layout_evaluator.metrics,
                            "color_metrics": color_evaluator.metrics
                        }
                    )
                    f.write(json_str + "\n")
                
                # 定期内存清理
                if (i + 1) % self.memory_cleanup_interval == 0:
                    self._cleanup_matplotlib_memory()
                    gc.collect()
                    
            except Exception as e:
                print(f"Error processing item {sub_index[i]} in process {rank}: {str(e)}")
                continue

    def _merge_process_results(self, batch_results_file):
        """合并单个批次的多进程结果"""
        batch_data = []
        
        for rank in range(self.run_config["num_processes"]):
            process_file = f"{batch_results_file}_{rank}"
            if os.path.exists(process_file) and os.path.getsize(process_file) > 0:
                try:
                    with open(process_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            if line.strip():
                                batch_data.append(json.loads(line.strip()))
                    os.remove(process_file)
                except Exception as e:
                    print(f"Warning: Could not read {process_file}: {str(e)}")
        
        # 保存批次结果
        if batch_data:
            with open(batch_results_file, 'w', encoding='utf-8') as f:
                for item in batch_data:
                    f.write(json.dumps(item) + '\n')

    def _merge_batch_results(self, num_batches):
        """合并所有批次的结果"""
        all_results = []
        
        for batch_idx in range(num_batches):
            batch_file = f"{self.results_file}_batch_{batch_idx}"
            if os.path.exists(batch_file) and os.path.getsize(batch_file) > 0:
                try:
                    with open(batch_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            if line.strip():
                                all_results.append(json.loads(line.strip()))
                    os.remove(batch_file)
                except Exception as e:
                    print(f"Warning: Could not read batch file {batch_file}: {str(e)}")
        
        # 保存最终结果
        if all_results:
            with open(self.results_file, 'w', encoding='utf-8') as f:
                for item in all_results:
                    f.write(json.dumps(item) + '\n')
            print(f"Final results saved to {self.results_file} with {len(all_results)} items")

    def _cleanup_memory(self):
        """内存清理机制"""
        # 清理matplotlib内存
        self._cleanup_matplotlib_memory()
        
        # 强制垃圾回收
        gc.collect()
        
        print("Memory cleanup completed")

    def _cleanup_matplotlib_memory(self):
        """优化matplotlib图表对象的内存管理"""
        # 关闭所有打开的图形
        plt.close('all')
        
        # 清理matplotlib缓存
        if hasattr(matplotlib, 'font_manager'):
            matplotlib.font_manager._rebuild()
        
        # 清理图形缓存
        plt.clf()
        plt.cla()

    @classmethod
    def from_config(
        cls,
        run_config,
        llm_config,
        agent_config,
    ):
        return cls(
            run_config=run_config,
            llm_config=llm_config,
            agent_config=agent_config,
        )