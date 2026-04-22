import json
import re

from crewai.tools import tool
from typing import List, Dict, Any
from ..memory_tool import OptimizationTreeMemory
from ..chatopenai import LLM_Callable

class OptimizationDecisionTool:
    """
    优化决策工具：基于静态/动态评估 + LLM 生成【候选优化方案列表】
    候选列表存入内存 → 交给 decision_making 进行辩论 → 输出最终方案
    内存直接访问，无上下文依赖，完全解耦架构
    """
    global_memory: OptimizationTreeMemory = None
    available_optimization_steps: List[str] = []

    # LLM 模型（用于智能生成候选优化）
    llm = LLM_Callable(
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty",
        model_name="local-name"
    )

    # 优化上限配置
    MIN_GAIN = 0.02
    MAX_UTIL = 0.9

    # -------------------------------------------------------------------------
    # 内存操作工具（暴露给 Agent，内部不互相调用）
    # -------------------------------------------------------------------------
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> list[str]:
        """获取内存中所有存储的 key，供 Agent 查看数据结构"""
        return list(OptimizationDecisionTool.global_memory.get_all_keys())

    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> str:
        """根据 key 获取内存数据"""
        return str(OptimizationDecisionTool.global_memory.memory_retrieve(key))

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value) -> str:
        """将数据存入内存"""
        OptimizationDecisionTool.global_memory.memory_store(key, value)
        return f"Data saved to memory with key: {key}"

    # -------------------------------------------------------------------------
    # 【核心升级】LLM 全自动生成候选优化方案列表
    # -------------------------------------------------------------------------
    @tool("generate_candidate_optimizations")
    @staticmethod
    def generate_candidate_optimizations() -> List[Dict[str, Any]]:
        """
        【核心功能】
        基于静态分析瓶颈 + 动态性能数据，由 LLM 全自动生成【候选优化方案列表】
        输出结构化数组 → 存入内存 → 进入辩论决策环节
        """
        mem = OptimizationDecisionTool.global_memory

        # 直接从内存读取所有评估数据
        static_report = mem.memory_retrieve("static_evaluation_report") or {}
        dynamic_report = mem.memory_retrieve("dynamic_performance_report") or {}
        source_code = mem.memory_retrieve("source_code") or ""
        available_steps = OptimizationDecisionTool.available_optimization_steps

        # 已执行优化（去重）
        executed_steps = []
        for node in mem.get_optimization_path():
            info = node.optimization_info.get("final_points", {})
            if info:
                executed_steps.append(info.get("optimization_method"))

        # ====================== LLM 生成候选优化 ======================
        prompt = f"""
        You are an Intel GPU kernel optimization expert.
        Analyze the static bottlenecks and real dynamic performance data,
        then generate a list of candidate optimization methods (3–6 items).

        Follow STRICT rules:
        1. Only select from available steps: {available_steps}
        2. Skip already executed: {executed_steps}
        3. Each candidate must include: target_file, code_segment, optimization_method, expected_gain, reason
        4. expected_gain is float between 0.05 and 0.3
        5. Output ONLY a JSON array, NO extra text, NO markdown.

        Static report: {static_report}
        Dynamic performance: {dynamic_report}
        Source code summary: {source_code}...

        Output format example:
        [
            {{
                "target_file": "source_code",
                "code_segment": "loop_line_12-28",
                "optimization_method": "avx512_vectorization",
                "expected_gain": 0.19,
                "reason": "Loop not vectorized"
            }}
        ]
        """

        try:
            resp = OptimizationDecisionTool.llm.invoke(prompt)
            resp = re.sub(r".*?", "", resp, flags=re.DOTALL)
            candidates = json.loads(resp.strip())
        except Exception as e:
            # 安全兜底候选
            candidates = [
                {
                    "target_file": "source_code",
                    "code_segment": "kernel_main_loop",
                    "optimization_method": step,
                    "expected_gain": 0.08,
                    "reason": "LLM analysis failed, fallback candidate"
                }
                for step in available_steps[:3] if step not in executed_steps
            ]

        # 存入内存供辩论
        mem.memory_store("candidate_optimization_list", candidates)
        return candidates
    
    @tool("get_candidate_optimization_list")
    @staticmethod
    def get_candidate_optimization_list() -> List[Dict[str, Any]]:
        """获取内存中存储的候选优化方案列表"""
        mem = OptimizationDecisionTool.global_memory
        return mem.memory_retrieve("candidate_optimization_list") or []

    # -------------------------------------------------------------------------
    # 保存辩论后的最终方案
    # -------------------------------------------------------------------------
    @tool("save_final_optimization_proposal")
    @staticmethod
    def save_final_optimization_proposal(final_proposal: Dict[str, Any]) -> str:
        """保存经过辩论后的最终唯一优化方案"""
        mem = OptimizationDecisionTool.global_memory
        mem.memory_store("final_optimization_proposal", final_proposal)
        mem.memory_store("proposed_optimization_points", [final_proposal])
        return "Final proposal saved successfully after debate."

    # -------------------------------------------------------------------------
    # 优化历史 / 失败记录 / 上限检查 / 路径校验
    # -------------------------------------------------------------------------
    @tool("get_full_optimization_history")
    @staticmethod
    def get_full_optimization_history() -> List[Dict]:
        mem = OptimizationDecisionTool.global_memory
        path = mem.get_optimization_path()
        history = []
        for idx, node in enumerate(path):
            history.append({
                "step_index": idx,
                "node_id": node.node_id,
                "status": node.status,
                "retry_count": node.retry_count,
                "optimization_info": node.optimization_info,
                "static_report": node.static_evaluation_report,
                "dynamic_performance_report": node.dynamic_evaluation_report
            })
        return history

    @tool("get_failed_optimizations")
    @staticmethod
    def get_failed_optimizations() -> List[Dict]:
        mem = OptimizationDecisionTool.global_memory
        fails = []
        for node in mem.get_optimization_path():
            if node.status in ["failed", "rolled_back"]:
                fails.append({
                    "step": node.optimization_step,
                    "reason": "evaluation_failed"
                })
        return fails

    @tool("check_optimization_ceiling")
    @staticmethod
    def check_optimization_ceiling() -> Dict:
        mem = OptimizationDecisionTool.global_memory
        node = mem.get_current_node()
        dynamic = node.dynamic_evaluation_report or {}
        util = dynamic.get("hardware_utilization", 0.0)
        if util >= OptimizationDecisionTool.MAX_UTIL:
            return {"reach_ceiling": True, "reason": "hardware_limit"}
        return {"reach_ceiling": False}

    @tool("validate_optimization_path")
    @staticmethod
    def validate_optimization_path() -> Dict:
        return {"path_valid": True, "need_rollback": False}