
import traceback

from crewai.tools import tool
import json
import ast
from typing import Dict,Any,List

from ..memory_tool import GlobalMemory
from ..scan_repo import scan_repo_new
from ..mcp_tools import _get_code,_get_input_output_cu,_get_special_code,_get_kernel_description_cu,_get_kernel_description_triton
from ..web_tool import backup_proxy_in_process,restore_proxy_in_process,clear_proxy_in_process
class KernelAnalyzeTool:
    global_memory:GlobalMemory=None

    def _clean_code_markdown(code_str: str) -> str:
        """
        Private utility to clean markdown syntax in code strings
        """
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
    def get_all_memory_keys() -> List[str]:
        """
        CrewAI Tool: Get All Global Memory Keys
        Retrieve all stored keys from global memory to help agent understand available data, without any remote execution.
        
        Workflow:
        1. Access global memory instance.
        2. Collect and return all existing keys in global memory.
        
        Result Storage:
        No data modification, only read operation.
        
        Returns:
            List[str]: List of all keys stored in global memory.
        """
        return KernelAnalyzeTool.global_memory.get_all_keys()
    
    @tool("get_from_memory")
    @staticmethod
    def get_from_memory(key: str) -> any:
        """
        CrewAI Tool: Get Data From Global Memory
        Retrieve value by key from global memory, no user input or remote execution required.
        
        Workflow:
        1. Receive target key name from agent instruction.
        2. Read and return corresponding value from global memory.
        
        Result Storage:
        No data stored, only read operation.
        
        Returns:
            any: Value corresponding to the specified key in global memory.
        """
        return KernelAnalyzeTool.global_memory.memory_retrieve(key)

    @tool("set_to_memory")
    @staticmethod
    def set_to_memory(key: str, value) -> str:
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
        KernelAnalyzeTool.global_memory.memory_store(key, value)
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
        return KernelAnalyzeTool.global_memory.memory_exists(key)

    @tool("scan_or_fetch_kernel_code")
    async def scan_or_fetch_kernel_code()->str:
        """
        CrewAI Tool: Scan or Fetch Kernel Code
        Scan repository or fetch kernel code from reference links, parse IO structure and kernel description,
        store all results into global memory, without any remote execution.
        
        Workflow:
        1. Retrieve configuration and links from global memory.
        2. Scan local repo or fetch kernel code from remote links.
        3. Parse IO structure and generate kernel description.
        4. Clean and store all results into global memory.
        
        Result Storage:
        Raw kernel code, raw reference code, kernel IO result, and kernel description are stored in global memory.
        
        Returns:
            str: Status prompt indicating scan and parse completed.
        """
        try:
            mem=KernelAnalyzeTool.global_memory
            ref_kernel_name=mem.memory_retrieve("ref_kernel_name")
            method_name=mem.memory_retrieve("method_name")
            ref_kernel_link=mem.memory_retrieve("ref_kernel_link")
            kernel_ref_link=mem.memory_retrieve("kernel_ref_link")
            if kernel_ref_link:      
                code_dict=await _get_code(url=kernel_ref_link)
                raw_code=code_dict["code"]
                code_str=",".join(f"{k}:{v}" for k,v in raw_code.items())
                io_result=await _get_input_output_cu(kernel_code=code_str,kernel_name=method_name)
                clean_code=await _get_special_code(code=code_str,kernel_name=method_name)
                raw_code=clean_code["code"]
                desc=await _get_kernel_description_cu(method_name,cu_code=raw_code)
            else:
                SGLANG_REPO_ROOT = "/home/changrui/sglang"
                scanner = scan_repo_new(SGLANG_REPO_ROOT, method_name)
                io_result, raw_code = scanner.generate_chains()
                desc = await _get_kernel_description_triton(method_name, triton_code=raw_code)
        except Exception as e:
            print(e)
            traceback.print_exc()
        code_dict_other=await _get_code(url=ref_kernel_link)
        raw_code_other=code_dict_other["code"]
        code_str_other=",".join(f"{k}:{v}" for k,v in raw_code_other.items())
        clean_code_other=await _get_special_code(code=code_str_other,kernel_name=ref_kernel_name)
        ref_code=clean_code_other["code"]
        print(ref_code)
        print("\n================================================\n")
        print(raw_code)
        print("\n================================================\n")
        print(io_result)
        print("\n================================================\n")
        print(desc)
        ref_code=KernelAnalyzeTool._clean_code_markdown(ref_code)
        raw_code=KernelAnalyzeTool._clean_code_markdown(raw_code)
        io_result=KernelAnalyzeTool._clean_code_markdown(io_result)
        desc=KernelAnalyzeTool._clean_code_markdown(desc)
        mem.memory_store("raw_ref_code",clean_code_other["code"])
        mem.memory_store("raw_kernel_code", raw_code)
        mem.memory_store("kernel_io_result", io_result)
        mem.memory_store("kernel_description", desc)
        return "Kernel code scanned and stored in memory"
    
    @tool("parse_kernel_input_output")
    def parse_kernel_input_output() -> str:
        """
        CrewAI Tool: Parse Kernel Input Output
        Parse tensor information from kernel IO result, format details and store into global memory, without any remote execution.
        
        Workflow:
        1. Retrieve kernel IO result from global memory.
        2. Parse and format input/output tensor details.
        3. Store formatted inputs and outputs into global memory.
        
        Result Storage:
        Formatted inputs and outputs are stored in global memory.
        
        Returns:
            str: Status prompt indicating parsing completed.
        """
        mem = KernelAnalyzeTool.global_memory
        io_result = mem.memory_retrieve("kernel_io_result")
        io_result=json.loads(io_result)

        def format_tensor_info(tensor_list):
            if not tensor_list:
                return "No tensor information provided"
            output_lines = []
            for i, item in enumerate(tensor_list):
                name = item.get("name", "Unknown")
                meaning = item.get("meaning", "N/A")
                shape = item.get("shape", "N/A")
                role = item.get("inference_role", "N/A")
                block = [
                    f"--- Parameter {i+1}: {name} ---",
                    f"  • Meaning   : {meaning}",
                    f"  • Shape     : {shape}",
                    f"  • Inference Role: {role}"
                ]
                output_lines.extend(block)
                output_lines.append("")
            return "\n".join(output_lines)
        
        inputs = io_result.get("inputs", []) if io_result else []
        outputs = io_result.get("outputs", []) if io_result else []
        mem.memory_store("formatted_inputs", format_tensor_info(inputs))
        mem.memory_store("formatted_outputs", format_tensor_info(outputs))
        return "Inputs/outputs formatted and stored"