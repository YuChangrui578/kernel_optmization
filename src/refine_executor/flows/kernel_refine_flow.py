import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)
import sys
import time
from typing import List,Any,Optional,Dict

from crewai.flow.flow import Flow,listen,start
from pydantic import BaseModel

from crews.code_evaluation_crew import CodeEvaluationCrew
from crews.decision_making_crew import DecisionMakerCrew
from crews.code_generation_crew import CodeGenerationCrew

from const import FIXED_OPTIMIZATION_STEPS
from tools.memory_tool import OptimizationTreeMemory
from tools.optimization_history_tool import OptimizationHistoryTool
from tools.optimization_validation_tool import OptimizationValidationTool

def confirm_continue(message="continue?(y/n)"):
    choice=input(message).strip().lower()
    if choice!="y":
        print("stop!")
        sys.exit(0)

def confirm_skip(message="skip?(y/n)"):
    choice=input(message).strip().lower()
    if choice!="y":
        return False
    return True

class KernelWorkflowState(BaseModel):
    id: str = "kernel-workflow-default"
    max_retries_per_step: int = 2
    initial_code: Dict[str, str] = {}
    optimization_completed: bool = False
    optimization_ceiling_reached: bool = False
    selected_optimization: Optional[Dict[str, Any]] = None
    execution_config: Dict[str, Any] = {}

class KernelOptimizationFlow(Flow[KernelWorkflowState]):
    initial_state=KernelWorkflowState

    def __init__(
        self,
        initial_code:Optional[Dict[str,str]]=None,
        max_retries_per_step:int=2,
        execution_config: Dict[str, Any] = None,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.state.initial_code=initial_code or {
            "source_code": "// Original Intel CPU kernel source code",
            "extension_code": "// Original Python binding (pybind11) code",
            "setup_code": "// Original setup.py / CMakeLists.txt"
        }
        self.state.max_retries_per_step=max_retries_per_step
        self.state.execution_config = execution_config or {}

        self.tree_memory=OptimizationTreeMemory(FIXED_OPTIMIZATION_STEPS)
        self.tree_memory.init_root_node(self.state.initial_code)

        self.history_tool=OptimizationHistoryTool(self.tree_memory)
        self.validation_tool=OptimizationValidationTool(self.tree_memory)

        self.evaludate_crew=CodeEvaluationCrew(self.tree_memory,execution_config)
        self.decision_crew=DecisionMakerCrew(self.tree_memory)
        self.kernel_generate_crew=CodeGenerationCrew(self.tree_memory)

        print(f"[Init] Intel CPU Kernel Optimization System initialized")
        print(f"[Init] Fixed optimization steps:{FIXED_OPTIMIZATION_STEPS}")

    @start("wait_next_run")
    def run_full_evaluation(self):
        print("\n" + "="*80)
        print("阶段 1/3: 全维度内核评估（真实机器执行）")
        print("="*80)
        
        print("\n启动全维度评估智能体，执行：静态分析→编译校验→正确性校验→性能测试...")
        if not confirm_skip("是否跳过评估阶段？"):
            streaming_output = self.evaluate_crew.crew().kickoff()
            for chunk in streaming_output:
                if chunk.chunk_type == "text":
                    print(f"[{chunk.agent.role}]{chunk.content}", end="")
                elif chunk.chunk_type == "tool_use":
                    print(f"\n[工具调用]{chunk.tool_name}:{chunk.tool_input}")
        
        # 检查评估结果，处理致命错误
        full_report = self.tree_memory.retrieve("code_evaluation_report") or {}
        compile_success = full_report.get("compile_result", {}).get("compile_success", True)
        correctness_pass = full_report.get("correctness_result", {}).get("correctness_pass", True)
        
        if not compile_success:
            print("\n[!] 编译失败，必须修复编译错误！")
        if not correctness_pass:
            print("\n[!] 正确性校验失败，必须修复功能问题！")
        
        confirm_continue("评估完成，是否进入优化决策阶段？")

    @listen(run_full_evaluation)
    def run_intelligent_decision(self):
        print("\n" + "="*80)
        print("阶段 2/3: 智能优化决策（双Agent辩论）")
        print("="*80)
        
        full_report = self.tree_memory.retrieve("code_evaluation_report") or {}
        print(f"评估状态：编译通过={full_report.get('compile_result',{}).get('compile_success')} | 正确性通过={full_report.get('correctness_result',{}).get('correctness_pass')}")
        print(f"可用优化方向: {FIXED_OPTIMIZATION_STEPS}")
        
        if not confirm_skip("是否跳过优化决策？"):
            streaming_output = self.decision_crew.crew().kickoff()
            for chunk in streaming_output:
                if chunk.chunk_type == "text":
                    print(f"[{chunk.agent.role}]{chunk.content}", end="")
                elif chunk.chunk_type == "tool_use":
                    print(f"\n[工具调用]{chunk.tool_name}:{chunk.tool_input}")
        
        # 获取最终决策
        final_plan = self.tree_memory.retrieve("final_optimization_plan")
        if not final_plan or not final_plan.get("need_optimize"):
            print(f"\n[!] 双Agent辩论结论：无需进一步优化")
            self.state.optimization_completed = True
            confirm_continue("是否查看最终结果？")
        else:
            # 提取选中的优化方案
            self.state.selected_optimization = {
                "optimization_direction": final_plan.get("final_points", [{}])[0].get("optimization_method", "unknown"),
                "code_location": final_plan.get("final_points", [{}])[0].get("code_segment", "unknown"),
                "priority": final_plan.get("priority", "performance_optimization"),
                "full_plan": final_plan
            }
            
            print(f"\n" + "="*60)
            print("✅ 智能决策完成！")
            print(f"🎯 优化优先级: {self.state.selected_optimization['priority']}")
            print(f"🎯 选中的优化方向: {self.state.selected_optimization['optimization_direction']}")
            print(f"📍 需要优化的代码位置: {self.state.selected_optimization['code_location']}")
            print("="*60)
            
            confirm_continue("是否进入代码生成阶段？")

    @listen(run_intelligent_decision)
    def run_code_generation(self):
        if self.state.optimization_completed:
            return
        
        print("\n" + "="*80)
        print("阶段 3/3: 优化代码生成")
        print("="*80)
        print(f"优化方向: {self.state.selected_optimization['optimization_direction']}")
        print(f"代码位置: {self.state.selected_optimization['code_location']}")
        
        if not confirm_skip("是否跳过代码生成？"):
            retry_count = 0
            success = False
            
            while retry_count <= self.state.max_retries_per_step and not success:
                print(f"\n尝试生成优化代码 (尝试 {retry_count+1}/{self.state.max_retries_per_step+1})...")
                streaming_output = self.kernel_generate_crew.crew().kickoff()
                for chunk in streaming_output:
                    if chunk.chunk_type == "text":
                        print(f"[{chunk.agent.role}]{chunk.content}", end="")
                    elif chunk.chunk_type == "tool_use":
                        print(f"\n[工具调用]{chunk.tool_name}:{chunk.tool_input}")
                
                # 检查结果
                current_node = self.tree_memory.get_current_node()
                if current_node and current_node.status == "success":
                    success = True
                    print(f"\n[✓] 优化代码生成成功！")
                else:
                    retry_count += 1
                    if retry_count <= self.state.max_retries_per_step:
                        print(f"\n[!] 优化失败，重试 {retry_count}/{self.state.max_retries_per_step}")
                        current_node.retry_count += 1
                    else:
                        print(f"\n[!] 达到最大重试次数，放弃本次优化")
                        self.tree_memory.rollback_to_parent()
        
        # 检查优化天花板
        ceiling_result = self.validation_tool.check_optimization_ceiling()
        if ceiling_result["reach_ceiling"]:
            print(f"\n[!] 检测到优化已达天花板：{ceiling_result.get('detail', ceiling_result['reason'])}")
            self.state.optimization_ceiling_reached = True
            confirm_continue("是否查看最终结果？")
        else:
            confirm_continue("本轮优化完成，是否进入下一轮全流程优化？")
            if not self.state.optimization_ceiling_reached:
                self.state.selected_optimization = None
                self.run_full_evaluation()

    @listen(run_code_generation)
    def output_final_result(self):
        print("\n" + "="*80)
        print("🎉 Intel CPU 内核优化全部完成！")
        print("="*80)
        
        final_path = self.tree_memory.get_optimization_path()
        final_report = self.tree_memory.retrieve("code_evaluation_report") or {}
        
        print(f"\n📊 完整优化历史：")
        for idx, node in enumerate(final_path):
            print(f"  轮次 {idx} | 状态: {node.status} | Node ID: {node.node_id}")
            if node.optimization_info:
                opt_dir = node.optimization_info.get("final_points", [{}])[0].get("optimization_method", "N/A")
                code_loc = node.optimization_info.get("final_points", [{}])[0].get("code_segment", "N/A")
                print(f"         优化方向: {opt_dir} | 代码位置: {code_loc}")
        
        print(f"\n📈 最终评估结果：")
        print(f"  编译通过: {final_report.get('compile_result', {}).get('compile_success', False)}")
        print(f"  正确性通过: {final_report.get('correctness_result', {}).get('correctness_pass', False)}")
        print(f"  最终延迟: {final_report.get('performance_result', {}).get('latency_ms', 'N/A')} ms")
        print(f"  硬件利用率: {final_report.get('performance_result', {}).get('hardware_utilization', 'N/A')}")
        print(f"  累计性能提升: {final_report.get('performance_result', {}).get('performance_gain', 0)*100:.1f}%")
        
        print("\n" + "="*80)
        confirm_continue("是否结束流程？")

    @listen(output_final_result)
    def wait_next_run(self):
        print("\n流程结束，等待60秒可重新运行...")
        time.sleep(60)

def kickoff():
    # 自定义初始代码
    INITIAL_CODE = {
        "source_code": "// Your original Intel CPU kernel source code",
        "extension_code": "// Your original Python binding (pybind11) code",
        "setup_code": "// Your original setup.py / CMakeLists.txt"
    }
    
    # 执行配置（可自定义编译/测试路径）
    EXECUTION_CONFIG = {
        "build_dir": "/home/sdp/kernel_build",
        "test_binary": "sglang_kernel_test",
        "benchmark_binary": "sglang_kernel_benchmark"
    }
    
    MAX_RETRIES = 2
    
    flow = KernelOptimizationFlow(
        initial_code=INITIAL_CODE,
        max_retries_per_step=MAX_RETRIES,
        execution_config=EXECUTION_CONFIG
    )
    flow.kickoff()


if __name__ == "__main__":
    kickoff()