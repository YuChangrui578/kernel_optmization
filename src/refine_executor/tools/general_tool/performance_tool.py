from crewai.tools import tool
from typing import Dict, Any

from refine_executor.src.refine_executor.tools.memory_tool import OptimizationTreeMemory

class DynamicPerformanceTool:
    global_memory: OptimizationTreeMemory = None
    @tool("run_dynamic_performance_evaluation")
    @staticmethod
    def run_dynamic_performance_evaluation() -> dict:
        """
        动态性能评估工具（框架版）
        仅返回固定模拟性能数据，后续可接入真实测速逻辑
        结果自动存入内存，无需手动保存
        """
        try:
            # ======================
            # 固定模拟动态性能结果
            # ======================
            performance_report = {
                "latency_ms": 8.2,                # 固定延迟
                "throughput_tps": 120000,         # 固定吞吐
                "hardware_utilization": 0.72,     # 固定利用率
                "gpu_memory_used_mb": 145.6,      # 固定显存占用
                "is_optimized": True,
                "status": "success"
            }

        except Exception as e:
            # 降级固定值
            performance_report = {
                "latency_ms": 15.0,
                "throughput_tps": 80000,
                "hardware_utilization": 0.4,
                "gpu_memory_used_mb": 200.0,
                "is_optimized": False,
                "status": "fallback"
            }

        # 自动存入内存（独立key，不与静态混合）
        DynamicPerformanceTool.global_memory.memory_store(
            "dynamic_performance_report", performance_report
        )
        DynamicPerformanceTool.global_memory.mark_status("dynamic_evaluated")

        return performance_report

    # ==========================
    # 获取动态性能报告（防失败）
    # ==========================
    @tool("get_dynamic_performance_report")
    @staticmethod
    def get_dynamic_performance_report() -> dict:
        """
        从内存获取动态性能报告
        永远返回有效结构，保证Agent不报错
        """
        report = DynamicPerformanceTool.global_memory.memory_retrieve("dynamic_performance_report")
        
        # 兜底固定值
        if not report:
            return {
                "latency_ms": 15.0,
                "throughput_tps": 80000,
                "hardware_utilization": 0.4,
                "gpu_memory_used_mb": 200.0,
                "is_optimized": False,
                "status": "not_evaluated"
            }
        return report

    # ==========================
    # 通用内存工具（对齐风格）
    # ==========================
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> list[str]:
        return list(DynamicPerformanceTool.global_memory.get_all_keys())

    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> str:
        return str(DynamicPerformanceTool.global_memory.memory_retrieve(key))

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value) -> str:
        DynamicPerformanceTool.global_memory.memory_store(key, value)
        return f"Dynamic tool: Data saved to memory with key: {key}"

    @tool("exists_in_memory")
    @staticmethod
    def exists_in_memory(key: str) -> bool:
        return DynamicPerformanceTool.global_memory.memory_exists(key)