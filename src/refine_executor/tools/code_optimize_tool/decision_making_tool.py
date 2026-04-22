from crewai.tools import tool
from typing import List, Dict, Any
from ..memory_tool import OptimizationTreeMemory

class DecisionMakingTool:
    """
    优化方案自由辩论决策工具
    功能：从候选优化列表中，通过双Agent自由辩论 → 选出唯一最优优化点
    不做结构化校验，给予Agent最大自由度
    所有数据直接从内存获取
    """

    global_memory: OptimizationTreeMemory = None
    available_optimization_steps: List[str] = []

    # -------------------------------------------------------------------------
    # 内存操作工具（暴露给Agent，内部直接使用memory方法）
    # -------------------------------------------------------------------------
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> list[str]:
        """获取内存中所有存储的key，供Agent感知数据结构"""
        return list(DecisionMakingTool.global_memory.get_all_keys())

    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> Any:
        """根据key从内存获取数据"""
        return DecisionMakingTool.global_memory.memory_retrieve(key)

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value: Any) -> str:
        """将数据存入内存"""
        DecisionMakingTool.global_memory.memory_store(key, value)
        return f"Data saved to memory with key: {key}"


    # -------------------------------------------------------------------------
    # 获取辩论所需全部信息（代码 + 候选列表 + 静态/动态报告）
    # 自由辩论版本 → 全部交给Agent判断
    # -------------------------------------------------------------------------
    @tool("get_debate_context")
    @staticmethod
    def get_debate_context() -> Dict[str, Any]:
        """
        获取自由辩论所需全部信息
        提供：代码、候选优化列表、静态评估、动态性能、优化历史
        不做任何处理，完全交给Agent自由判断
        """
        mem = DecisionMakingTool.global_memory

        return {
            "source_code": mem.memory_retrieve("source_code") or "",
            "static_evaluation": mem.memory_retrieve("static_evaluation_report") or {},
            "dynamic_performance": mem.memory_retrieve("dynamic_performance_report") or {},
            "candidate_optimization_list": mem.memory_retrieve("candidate_optimization_list") or [],
            "available_optimization_steps": DecisionMakingTool.available_optimization_steps,
            "optimization_history": mem.get_optimization_path()
        }

    # -------------------------------------------------------------------------
    # 保存单轮辩论内容（自由格式）
    # -------------------------------------------------------------------------
    @tool("save_debate_round")
    @staticmethod
    def save_debate_round(round_content: Dict[str, Any]) -> str:
        """保存单轮辩论内容，自由格式，无结构限制"""
        mem = DecisionMakingTool.global_memory
        debate_history = mem.memory_retrieve("debate_history") or []
        debate_history.append(round_content)
        mem.memory_store("debate_history", debate_history)
        return "Single debate round saved successfully."

    # -------------------------------------------------------------------------
    # 自由辩论结束 → 输出【唯一最优】优化点
    # -------------------------------------------------------------------------
    @tool("submit_best_optimization_from_debate")
    @staticmethod
    def submit_best_optimization_from_debate(best_proposal: Dict[str, Any]) -> Dict[str, Any]:
        """
        自由辩论完成后，提交唯一最优优化方案
        仅保证输出一个，不做任何额外校验
        """
        return {
            "need_optimize": True,
            "best_proposal": best_proposal,
            "final_points": [best_proposal],
            "single_optimization_only": True,
            "note": "Best proposal selected via free debate"
        }

    # -------------------------------------------------------------------------
    # 保存最终决策（唯一最优方案）
    # -------------------------------------------------------------------------
    @tool("save_final_optimization_decision")
    @staticmethod
    def save_final_optimization_decision(final_decision: Dict[str, Any]) -> str:
        """
        保存辩论后的最终唯一优化决策
        如需优化，自动创建新的子节点
        """
        mem = DecisionMakingTool.global_memory
        mem.memory_store("final_optimization_plan", final_decision)

        if final_decision.get("need_optimize"):
            mem.create_child_node(opt_info={
                "final_points": final_decision["final_points"],
                "debate_source": "free_debate"
            })

        return "Final optimization decision saved successfully."

    # -------------------------------------------------------------------------
    # 获取辩论历史
    # -------------------------------------------------------------------------
    @tool("get_full_debate_history")
    @staticmethod
    def get_full_debate_history() -> List[Dict]:
        """获取完整自由辩论历史"""
        mem = DecisionMakingTool.global_memory
        return mem.memory_retrieve("debate_history") or []