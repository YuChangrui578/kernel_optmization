import json
import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)
import time
from typing import Optional
from pydantic import BaseModel
from crewai.flow.flow import Flow, listen, or_, router, start

from refine_executor.crews.kernel_analyzer_crew import KernelAnalyzerCrew
from refine_executor.crews.ut_generator_crew import UTGeneratorCrew
from refine_executor.crews.generate_init_code_crew import CodeInitGenerationCrew
from refine_executor.crews.optimize_init_code_crew import CodeOptimizeInitCrew
from refine_executor.crews.code_correctness_crew import CodeCorrectnessCrew
from refine_executor.crews.code_compile_crew import CodeCompileCrew
from refine_executor.tools.memory_tool import GlobalMemory

def confirm_continue(message="continue? (y/n) "):
    choice = input(message).strip().lower()
    if choice != "y":
        print("Stopped!")
        sys.exit(0)

def confirm_skip(message="skip? (y/n) "):
    choice = input(message).strip().lower()
    return choice == "y"

class KernelWorkflowState(BaseModel):
    id: str = "kernel-workflow"
    analysis_done: bool = False
    ut_generated: bool = False
    code_generated: bool = False
    compile_passed: bool = False
    ut_passed: bool = False
    needs_optimize: bool = False
    optimize_type: str = None  # "compile" / "correctness" / "manual"
    verify_passed: bool = False
    max_iter: int = 5
    current_iter: int = 0

class KernelWorkflowFlow(Flow[KernelWorkflowState]):
    initial_state = KernelWorkflowState

    def __init__(
        self,
        method_name: str,
        ref_kernel_name: str,
        human_question: str,
        ut_link: Optional[str],
        ref_kernel_link: Optional[str],
        remote_host: str,
        remote_user: str,
        remote_pwd: str,
        remote_folder: str,
        remote_ut_path: str,
        kernel_ref_link:str,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.global_memory = GlobalMemory()
        self.global_memory.memory_store("method_name", method_name)
        self.global_memory.memory_store("ref_kernel_name", ref_kernel_name)
        self.global_memory.memory_store("human_question", human_question)
        self.global_memory.memory_store("ut_link", ut_link)
        self.global_memory.memory_store("ref_kernel_link", ref_kernel_link)
        self.global_memory.memory_store("remote_host", remote_host)
        self.global_memory.memory_store("remote_user", remote_user)
        self.global_memory.memory_store("remote_pwd", remote_pwd)
        self.global_memory.memory_store("remote_folder", remote_folder)
        self.global_memory.memory_store("remote_ut_path", remote_ut_path)
        self.global_memory.memory_store("kernel_ref_link",kernel_ref_link)
        self.global_memory.memory_store("current_iter", 0)
        self.global_memory.memory_store("max_iter", 5)
        self.global_memory.memory_store("ut_run_error", "")

    @start("wait_next_run")
    def run_kernel_analyze(self):
        print("\n" + "="*60)
        print("🚀 流程1：内核语义分析")
        print("="*60)
        if not confirm_skip("跳过内核分析？"):
            crew = KernelAnalyzerCrew(self.global_memory)
            out = crew.crew().kickoff()
            self.print_stream(out)
        self.state.analysis_done = True
        confirm_continue("进入UT生成？")
        return "run_kernel_analyze"

    @listen("run_kernel_analyze")
    def run_ut_generate(self):
        print("\n" + "="*60)
        print("🚀 流程2：UT生成/改写")
        print("="*60)
        if not confirm_skip("跳过UT生成？"):
            crew = UTGeneratorCrew(self.global_memory)
            out = crew.crew().kickoff()
            self.print_stream(out)
        self.state.ut_generated = True
        confirm_continue("进入初始代码生成？")
        return "run_ut_generate"
    
    @listen("run_ut_generate")
    def run_init_code_generate(self):
        print("\n" + "="*60)
        print("🚀 流程3：初始代码生成")
        print("="*60)
        if not confirm_skip("跳过初始代码生成？"):
            crew = CodeInitGenerationCrew(self.global_memory)
            out = crew.crew().kickoff()
            self.print_stream(out)
        confirm_continue("进入远程编译？")
        return "run_init_code_generate"

    @listen("run_init_code_generate")
    def run_compile(self):
        print("\n" + "="*60)
        print("🚀 流程4：远程编译")
        print("="*60)
        if not confirm_skip("跳过远程编译？"):
            crew = CodeCompileCrew(self.global_memory)
            out = crew.crew().kickoff()
            self.print_stream(out)
        confirm_continue("进入下一步？")
        res = self.global_memory.memory_retrieve("compile_result")
        import ast
        res=ast.literal_eval(res) if isinstance(res,str) else res
        self.state.compile_passed = res.get("flag", False)
        return "run_compile"
    
    @router("run_compile")
    def after_compile(self):
        # 编译失败 → 优化编译
        if not self.state.compile_passed:
            self.state.optimize_type = "compile"
            return "after_compile_next"
        print(1)
        # 编译成功 → 进入 UT 测试
        return "before_run_correctness"

    @listen("before_run_correctness")
    def run_correctness(self):
        print("\n" + "="*60)
        print("🚀 流程5：远程正确性验证")
        print("="*60)
        if not confirm_skip("跳过远程正确性验证？"):
            crew = CodeCorrectnessCrew(self.global_memory)
            out = crew.crew().kickoff()
            self.print_stream(out)
        confirm_continue("进入下一步？")
        ut_error = self.global_memory.memory_retrieve("ut_run")
        import ast 
        ut_error=ast.literal_eval(ut_error) if isinstance(ut_error,str) else ut_error
        self.state.ut_passed = ut_error["flag"]
        self.state.current_iter += 1
        return "run_correctness"
    
    @router("run_correctness")
    def after_ut(self):
        # 迭代次数超限 → 结束
        if self.state.current_iter >= self.state.max_iter:
            return "finish"
        
        # UT 失败 → 正确性优化
        if not self.state.ut_passed:
            self.state.optimize_type = "correctness"
        else:
            # UT 成功 → 人工优化
            self.state.optimize_type = "manual"
        
        return "after_ut_next"

    @listen(or_("after_ut_next","after_compile_next"))
    def run_optimization(self):
        print("\n" + "="*60)
        print("🚀 流程6：远程编译 & 运行 & 自动修复")
        print("="*60)
        if not confirm_skip("跳过远程验证？"):
            crew = CodeOptimizeInitCrew(self.global_memory,optimize_type=self.state.optimize_type)
            out = crew.crew().kickoff()
            self.print_stream(out)
        print("\n✅ 全流程完成！")
        return "run_optimization"

    @router("run_optimization")
    def after_optimization(self):
        # 优化完成 → 重新编译验证
        return "run_init_code_generate"

    @listen("after_ut")
    def finish(self):
        print("\n🎉 全流程完成！")
        self.state.verify_passed = True
        return "finish"

    def print_stream(self, out):
        for chunk in out:
            if chunk.chunk_type == "text":
                print(f"[{chunk.agent.role}] {chunk.content}", end="")
            elif chunk.chunk_type == "tool_use":
                print(f"\n[TOOL] {chunk.tool_name}")


def kickoff():
    method_name= "create_flashinfer_kv_indices"
    ref_kernel_name= "fused_sigmoid_gating_delta_rule_update_kernel_impl"
    human_question=f"Write a '{method_name}' kernel,and by invoking at::vec, the optimal instruction set for different CPU architectures (AVX2, AVX-512, NEON, etc.) is automatically adapted to, eliminating the need to manually write Intrinsics code."
    ut_link= "https://github.com/sgl-project/sglang/blob/main/test/registered/attention/test_create_kvindices.py"
    ref_kernel_link="https://github.com/sgl-project/sglang/blob/main/sgl-kernel/csrc/cpu/mamba/fla.cpp"
    kernel_ref_link= "https://github.com/sgl-project/sglang/blob/main/python/sglang/srt/layers/attention/utils.py"
    remote_host= "10.239.60.71"
    remote_user = "yuchangrui"
    remote_pwd = "Ycr2wy1314"
    remote_folder= f"/home/yuchangrui/intel_{method_name}"
    remote_ut_path = f"/home/yuchangrui/intel_{method_name}/test_create_kvindices_new.py"

    
    flow = KernelWorkflowFlow(
        method_name=method_name,
        ref_kernel_name=ref_kernel_name,
        human_question=human_question,
        ut_link=ut_link,
        ref_kernel_link=ref_kernel_link,
        remote_host=remote_host,
        remote_user=remote_user,
        remote_pwd=remote_pwd,
        remote_folder=remote_folder,
        remote_ut_path=remote_ut_path,
        kernel_ref_link=kernel_ref_link
    )
    flow.kickoff()


if __name__ == "__main__":
    kickoff()