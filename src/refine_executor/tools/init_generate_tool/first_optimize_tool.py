import traceback
import asyncio
from typing import Dict, Any
from crewai.tools import tool
from ..mcp_tools import (
    _generate_init_code_ref_ut_general,
    _compile_refine_general,
    _rewrite_correctness_review,
    _correctness_refine_general,
    _rewrite_ut_review,
    _refine_ut_general
)
from ..memory_tool import GlobalMemory
from ..chatopenai import LLM_Callable

class FirstOptimizeTool:
    """
    【纯优化模块】
    职责：代码生成、编译修复、功能修复、UT修复、人工决策
    不包含：任何远程上传、任何远程执行
    """
    optimize_type:str=None
    global_memory:GlobalMemory=None
    llm=LLM_Callable(
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty",
        model_name="local-name"
    )

    @staticmethod
    def clean_markdown(code_str: str) -> str:
        code_str = code_str.strip()
        if code_str.startswith("```python"):
            code_str = code_str[len("```python"):]
        if code_str.startswith("```json"):
            code_str = code_str[len("```json"):]
        if code_str.endswith("```"):
            code_str = code_str[:-len("```")]
        return code_str.replace("\\n", "\n")
    
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> list[str]:
        """
        CrewAI Tool: Get All Global Memory Keys
        Retrieve all stored keys from global memory to understand available data, without any remote execution.

        Workflow:
        1. Access global memory instance.
        2. Collect and return all existing keys in global memory.

        Result Storage:
        No data modification, only read operation.

        Returns:
            list[str]: List of all keys stored in global memory.
        """
        return list(FirstOptimizeTool.global_memory.get_all_keys())

    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> str:
        """
        CrewAI Tool: Get Data From Global Memory
        Retrieve value by key from global memory, no user input or remote execution required.

        Workflow:
        1. Receive target key name from agent instruction.
        2. Read and return corresponding value from global memory.

        Result Storage:
        No data stored, only read operation.

        Returns:
            str: Value corresponding to the specified key in global memory.
        """
        return str(FirstOptimizeTool.global_memory.memory_retrieve(key))

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value: str) -> str:
        """
        CrewAI Tool: Set Data To Global Memory
        Store key-value data into global memory, without any remote execution.

        Workflow:
        1. Receive key and target value from agent instruction.
        2. Store data into global memory persistently.

        Result Storage:
        The input value is stored under the specified key in global memory.

        Returns:
            str: Status prompt indicating data storage completed.
        """
        FirstOptimizeTool.global_memory.memory_store(key, value)
        return f"Data successfully stored to global memory with key: {key}"

    @tool("exists_in_memory")
    @staticmethod
    def exists_in_memory(key: str) -> bool:
        """
        CrewAI Tool: Check Key Exists In Global Memory
        Check whether a key exists in global memory, without any remote execution.

        Workflow:
        1. Receive target key to check existence.
        2. Return existence status from global memory.

        Returns:
            bool: True if key exists, False otherwise.
        """
        return FirstOptimizeTool.global_memory.memory_exists(key)

    # ==============================
    # 【统一优化入口】由 optimize_type 自动分发
    # ==============================
    @tool("execute_optimize")
    async def execute_optimize():
        """
        CrewAI Tool: Unified Optimization Entry
        Automatically distribute and execute corresponding optimization tasks according to the global optimize_type, without any remote operation.
        
        Optimization Distribution:
        - compile: Perform compilation error repair
        - correctness: Perform kernel or UT logic repair
        - manual: Perform manual optimization (default to UT optimization)
        
        Returns:
            str: Optimization execution status prompt, or prompt for invalid optimize_type.
        """
        opt_type = FirstOptimizeTool.optimize_type
        print(f"\n🔧 执行优化类型: {opt_type}")

        if opt_type == "compile":
            return await FirstOptimizeTool.refine_compile.arun()

        elif opt_type == "correctness":
            return await FirstOptimizeTool.refine_ut_or_kernel.arun()

        elif opt_type == "manual":
            return await FirstOptimizeTool.auto_ut_refine.arun()

        else:
            return "No valid optimize type"

    # ==============================
    # 编译优化（compile）
    # ==============================
    @tool("refine_compile")
    async def refine_compile():
        """
        CrewAI Tool: Compilation Repair
        Repair compilation errors based on the compilation result stored in global memory, without any remote execution.
        
        Check Logic:
        If compilation has already passed (flag is True), return directly without repair.
        
        Result Storage:
        The refined source code, extension code and setup code are stored back in global memory to update the corresponding fields.
        
        Returns:
            str: Compilation repair status prompt, or prompt that compilation has already passed.
        """
        mem = FirstOptimizeTool.global_memory
        m = mem.memory_retrieve
        cr = m("compile_result")
        import ast
        cr=ast.literal_eval(cr) if isinstance(cr, str) else cr
        if cr.get("flag", False):
            return "Compile already passed"

        refined = await _compile_refine_general(
            text=m("human_question"),
            extension_name=f"{m('method_name')}_extension.cpp",
            method_name=m("method_name"),
            setup_name="setup.py",
            kernel_name=f"intel_{m('method_name')}_kernel.cpp",
            package_name=f"intel_{m('method_name')}",
            source_code=m("source_code"),
            extension_code=m("extension_code"),
            setup_code=m("setup_code"),
            feedback=cr["error"][:5000],
            description=m("kernel_description"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        mem.memory_store("source_code", refined["source_code"])
        mem.memory_store("extension_code", refined["extension_code"])
        mem.memory_store("setup_code", refined["setup_code"])
        return "Compile refine done"

    # ==============================
    # 正确性优化（correctness）
    # ==============================
    # async def refine_correctness_auto():
    #     """统一封装：自动选择修复 Kernel 或 UT"""
    #     return await FirstOptimizeTool.refine_ut_or_kernel()

    @tool("auto_correctness_and_ut_refine")
    async def auto_correctness_refine():
        """
        CrewAI Tool: Kernel Logic Repair
        Repair kernel logic errors based on UT runtime errors stored in global memory, without any remote execution.
        
        Workflow:
        1. Retrieve UT runtime error from global memory; return directly if no error exists.
        2. Generate repair strategy based on error information and code content.
        3. Allow manual selection of using the generated strategy or custom strategy.
        4. Perform kernel logic repair and update the corresponding code in global memory.
        
        Result Storage:
        The refined source code, extension code and setup code are stored back in global memory.
        
        Returns:
            str: Kernel repair status prompt, or prompt that no error exists.
        """
        mem = FirstOptimizeTool.global_memory
        err = mem.memory_retrieve("ut_run_error")
        if not err:
            return "No error"

        m = mem.memory_retrieve
        review = await _rewrite_correctness_review(
            review=err,
            source_code=m("source_code"),
            extension_code=m("extension_code"),
            setup_code=m("setup_code"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs"),
            description=m("kernel_description")
        )
        print(f"优化策略: {review}")
        s = input("输入1采用，其他自定义:").strip()
        rev = review if s == "1" else input("输入自定义策略:")

        refined = await _correctness_refine_general(
            text=m("human_question"),
            extension_name=f"{m('method_name')}_extension.cpp",
            method_name=m("method_name"),
            setup_name="setup.py",
            kernel_name=f"intel_{m('method_name')}_kernel.cpp",
            package_name=f"intel_{m('method_name')}",
            review=rev,
            source_code=m("source_code"),
            extension_code=m("extension_code"),
            setup_code=m("setup_code"),
            ut_code=m("final_ut_code"),
            kernel_ref_code=m("raw_kernel_code"),
            description=m("kernel_description"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        mem.memory_store("source_code", refined["source_code"])
        mem.memory_store("extension_code", refined["extension_code"])
        mem.memory_store("setup_code", refined["setup_code"])
        return "Kernel corrected"

    @tool("refine_review")
    async def auto_ut_refine():
        """
        CrewAI Tool: UT Repair
        Repair UT code errors based on UT runtime errors stored in global memory, without any remote execution.
        
        Workflow:
        1. Retrieve UT runtime error from global memory; return directly if no error exists.
        2. Generate UT repair strategy based on error information and current UT code.
        3. Allow manual selection of using the generated strategy or custom strategy.
        4. Perform UT code repair, clean the format, and update it in global memory.
        
        Result Storage:
        The refined and formatted UT code is stored back in the "final_ut_code" key of global memory.
        
        Returns:
            str: UT repair status prompt, or prompt that no error exists.
        """
        mem = FirstOptimizeTool.global_memory
        err = mem.memory_retrieve("ut_run_error")
        if not err:
            return "No error"

        m = mem.memory_retrieve
        review = await _rewrite_ut_review(
            review=err,
            ut_code=m("final_ut_code"),
            description=m("kernel_description"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        print(f"优化策略: {review}")
        s = input("输入1采用:").strip()
        rev = review if s == "1" else input("自定义:")

        new_ut = await _refine_ut_general(
            ut_code=m("final_ut_code"),
            review=rev,
            method_name=m("method_name"),
            source_code=m("source_code"),
            extension_code=m("extension_code"),
            setup_code=m("setup_code"),
            package_name=f"intel_{m('method_name')}",
            kernel_ref_code=m("raw_kernel_code"),
            description=m("kernel_description"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        mem.memory_store("final_ut_code", FirstOptimizeTool.clean_markdown(new_ut))
        return "UT refined"

    # ==============================
    # 手动选择：修复 UT 或 Kernel
    # ==============================
    @tool("refine_ut_or_kernel")
    async def refine_ut_or_kernel():
        """
        CrewAI Tool: Manual Optimization Direction Selection
        Allow manual selection of optimization direction (UT repair or Kernel repair), and execute the corresponding repair task.
        
        Selection Logic:
        - Input 1: Execute UT repair (auto_ut_refine)
        - Input 2: Execute Kernel logic repair (auto_correctness_refine)
        - Other inputs: Return invalid selection prompt
        
        Returns:
            str: Execution result of the selected optimization task, or invalid selection prompt.
        """
        c = input("1=优化UT, 2=优化Kernel:").strip()
        if c == "1":
            return await FirstOptimizeTool.auto_ut_refine.arun()
        elif c == "2":
            return await FirstOptimizeTool.auto_correctness_refine.arun()
        return "Invalid choice"

    # ==============================
    # 辅助工具
    # ==============================
    @tool("get_iteration_status")
    def get_iteration_status() -> Dict[str, Any]:
        """
        CrewAI Tool: Get Iteration Status
        Retrieve and return the current optimization iteration status from global memory, providing data support for optimization decision-making.
        
        Returned Information:
        - current_iteration: Current iteration count
        - max_iteration: Maximum iteration limit
        - fix_strategy: Correctness repair strategy
        - has_code: Whether source code exists in global memory
        - compile_success: Compilation result status
        - ut_error: UT runtime error information
        
        Returns:
            Dict[str, Any]: Dictionary containing current iteration status information.
        """
        mem = FirstOptimizeTool.global_memory
        return {
            "current_iteration": mem.memory_retrieve("current_iter"),
            "max_iteration": mem.memory_retrieve("max_iter"),
            "fix_strategy": mem.memory_retrieve("correctness_fix_strategy"),
            "has_code": mem.memory_exists("source_code"),
            "compile_success": mem.memory_retrieve("compile_result"),
            "ut_error": mem.memory_retrieve("ut_run_error"),
        }
    
    @tool("manual_refine")
    async def manual_refine():
        """
        CrewAI Tool: Manual Optimization
        Perform manual-guided kernel code refinement based on custom repair strategy input by the user, without any remote execution.
        
        Workflow:
        1. Get custom repair strategy input by the user.
        2. Perform kernel code refinement according to the custom strategy.
        3. Update the refined code in global memory.
        
        Result Storage:
        The refined source code, extension code and setup code are stored back in global memory.
        
        Returns:
            str: Manual optimization status prompt.
        """
        mem = FirstOptimizeTool.global_memory

        m = mem.memory_retrieve
        rev = input("自定义:")

        refined = await _correctness_refine_general(
            text=m("human_question"),
            extension_name=f"{m('method_name')}_extension.cpp",
            method_name=m("method_name"),
            setup_name="setup.py",
            kernel_name=f"intel_{m('method_name')}_kernel.cpp",
            package_name=f"intel_{m('method_name')}",
            review=rev,
            source_code=m("source_code"),
            extension_code=m("extension_code"),
            setup_code=m("setup_code"),
            ut_code=m("final_ut_code"),
            kernel_ref_code=m("raw_kernel_code"),
            description=m("kernel_description"),
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        mem.memory_store("source_code", refined["source_code"])
        mem.memory_store("extension_code", refined["extension_code"])
        mem.memory_store("setup_code", refined["setup_code"])
        return "manual refined"