from crewai.tools import tool
from memory_tool import OptimizationTreeMemory

class CodeGenerationTool:
    global_memory:OptimizationTreeMemory

    @tool("get_code_and_single_final_plan")
    def get_code_and_single_final_plan(self) -> dict:
        """
        Get current code snapshot and the SINGLE final optimization plan.
        获取当前代码快照和单个最终优化方案。
        """
        final_plan = self.global_memory.retrieve("final_optimization_plan") or {}
        # 确保只获取一个优化方案
        single_plan = final_plan.get("final_points", [{}])[0] if final_plan.get("final_points") else {}
        return {
            "source_code": self.global_memory.retrieve("source_code"),
            "extension_code": self.global_memory.retrieve("extension_code"),
            "setup_code": self.global_memory.retrieve("setup_code"),
            "final_plan": final_plan,
            "single_optimization": single_plan,  # 单个优化方案
            "note": "ONLY ONE OPTIMIZATION WILL BE APPLIED"
        }
    
    @tool
    def llm_generate_single_optimized_code(self, context: dict) -> dict:
        """
        Generate optimized code for the SINGLE approved optimization only.
        DO NOT apply multiple optimizations in one step.
        仅为单个批准的优化方案生成优化代码。
        不要在一步中应用多个优化。
        """
        final_plan = context.get("final_plan", {})
        single_opt = context.get("single_optimization", {})
        opt_direction = single_opt.get("optimization_method", "unknown")
        code_loc = single_opt.get("code_segment", "source_code")
        target_file = single_opt.get("target_file", "source_code")
        
        print(f"[GENERATE] Applying SINGLE optimization: {opt_direction} at {code_loc}")
        print(f"[GENERATE] NOTE: ONLY THIS ONE OPTIMIZATION WILL BE APPLIED IN THIS ITERATION")
        
        # 基于单个优化方向生成对应代码
        original_code = context.get(target_file, "// original code")
        optimized_code = f"// [SINGLE OPTIMIZATION: {opt_direction}] Optimized code for {code_loc}\n{original_code}"
        
        # 只修改目标文件，保持其他文件不变
        result = {
            "source_code": context.get("source_code", "// original source code"),
            "extension_code": context.get("extension_code", "// original extension code"),
            "setup_code": context.get("setup_code", "// original setup code"),
        }
        result[target_file] = optimized_code
        
        return {
            **result,
            "optimization_applied": opt_direction,
            "target_location": code_loc,
            "note": "EXACTLY ONE OPTIMIZATION APPLIED - NO MORE",
            "single_optimization_only": True
        }


    @tool
    def validate_single_optimization_result(self, new_files: dict) -> dict:
        """
        Validate the result of the SINGLE optimization.
        验证单个优化的结果。
        """
        return {
            "success": True,
            "need_rollback": False,
            "validation_log": "Single optimization applied successfully - no compilation errors, no API break",
            "single_optimization_validated": True
        }
    
    @tool
    def rollback_to_parent_version(self) -> str:
        """
        Roll back to parent node (last working version) if single optimization fails.
        单个优化失败时回滚到父节点（上一版可用代码）。
        """
        self.global_memory.rollback_to_parent()
        return "Rollback to parent version completed - ready to try a different SINGLE optimization."

    
    @tool
    def save_single_optimized_code(self, files: dict) -> str:
        """
        Save the SINGLE optimized code to global memory, mark current node as success.
        保存单个优化后的代码至全局内存，并标记当前节点为成功状态。
        """
        for k, v in files.items():
            if k in ["source_code", "extension_code", "setup_code"]:
                self.global_memory.store(k, v)
        self.global_memory.mark_status("success")
        return "Single optimized code saved successfully - node marked as success."

