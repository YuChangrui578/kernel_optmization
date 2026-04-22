from crewai.tools import tool
from typing import List,Optional,Dict,Any
from pydantic import BaseModel,Field
from crewai.llm import LLM
from ..memory_tool import OptimizationTreeMemory
import os
import subprocess
from ..chatopenai import LLM_Callable
import json
import re
from ..remote_evaluation_tool import GeneralEvaluator

class CodeEvaluationTool:
    global_memory : OptimizationTreeMemory=None
    llm=LLM_Callable(
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty",
        model_name="local-name"
    )

    @staticmethod
    def _clean_code_markdown(code_str: str) -> str:
        """
        Private utility to clean markdown syntax in code strings
        私有工具方法：清理代码字符串中的Markdown语法标记
        """
        code_str = code_str.strip()
        if code_str.startswith("```python"):
            code_str = code_str[len("```python"):]

        if code_str.startswith("```json"):
            code_str = code_str[len("```json"):]
        if code_str.endswith("```"):
            code_str = code_str[:-len("```")]

        return code_str.replace("\\n", "\n")

    @tool("llm_static_analysis_and_evaluate")
    def llm_static_analysis_and_evaluate()->dict:
        """使用大语言模型对Intel GPU内核代码进行全自动静态分析与性能评估
        分析维度：性能瓶颈、编译风险、SIMD/向量化优化机会、基线延迟预估、硬件利用率预估
        无需真实运行代码，仅通过源码静态分析输出专业级内核评估指标"""
        source_code = CodeEvaluationTool.global_memory.memory_retrieve("source_code")
        extension_code = CodeEvaluationTool.global_memory.memory_retrieve("extension_code")
        setup_code = CodeEvaluationTool.global_memory.memory_retrieve("setup_code")
        prompt = f"""
        你是一位资深的Intel GPU计算内核优化专家。请对以下内核代码进行严格的静态分析，并以合法JSON格式返回结果。

        【内核源码】
        {source_code}

        【Python绑定代码】
        {extension_code}

        【编译脚本】
        {setup_code}

        请严格按照以下JSON结构输出，不要添加任何额外解释：
        {{
            "performance_bottlenecks": ["数组类型，列出1-3个核心瓶颈"],
            "compilation_risk": true/false,
            "simd_opportunity": true/false,
            "baseline_latency_ms": 浮点数字,
            "hardware_utilization": 0~1之间浮点数
        }}

        分析要求：
        1. 瓶颈必须是Intel XMX/SIMD/内存瓶颈/循环未向量化等真实内核问题
        2. 编译风险：是否存在语法错误、类型不匹配、缺少头文件、编译选项错误
        3. SIMD机会：是否可使用AVX-512、AMX、Intel SIMD指令
        4. 基线延迟：根据计算量估算（单位ms）
        5. 硬件利用率：0~1，越低越有优化空间
        """
        try:
            # LLM调用
            response = CodeEvaluationTool.llm.invoke(prompt)
            response=re.sub(r"<think>.*?</think>","",response,flags=re.DOTALL)
            analysis_result=json.loads(response.strip())
            #存入memory
            

        except Exception as e:
            # 降级返回安全默认值
            analysis_result = {
                "performance_bottlenecks": ["static_analysis_failed", "unknown_bottleneck"],
                "compilation_risk": True,
                "simd_opportunity": False,
                "baseline_latency_ms": 15.0,
                "hardware_utilization": 0.4
            }
        
        CodeEvaluationTool.global_memory.memory_store(
            "static_evaluation_report", analysis_result)
        # 标记状态
        CodeEvaluationTool.global_memory.mark_status("static_analyzed")
        return analysis_result
    

    @tool("get_static_evaluation_report")
    @staticmethod
    def get_static_evaluation_report() -> dict:
        """
        从内存中获取静态分析报告，永远返回有效结构，防止Agent工具调用失败。
        """
        report = CodeEvaluationTool.global_memory.memory_retrieve("static_evaluation_report")
        if not report:
            return {
                "performance_bottlenecks": ["no_analysis_yet"],
                "compilation_risk": True,
                "simd_opportunity": False,
                "baseline_latency_ms": 15.0,
                "hardware_utilization": 0.4
            }
        return report
    
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> list[str]:
        """获取全局内存中所有存储的key，仅用于查看数据结构"""
        return list(CodeEvaluationTool.global_memory.get_all_keys())

    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> str:
        """根据key从内存获取数据"""
        return str(CodeEvaluationTool.global_memory.memory_retrieve(key))

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value) -> str:
        """将数据存入内存"""
        CodeEvaluationTool.global_memory.memory_store(key, value)
        return f"Data saved to memory with key: {key}"
