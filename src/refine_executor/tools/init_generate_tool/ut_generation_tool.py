from crewai.tools import tool
from typing import Dict, Any, List

from ..memory_tool import GlobalMemory 
from ..mcp_tools.PromptTools import (
    _get_code,
    _rewrite_ut_code,
    _rewrite_ut_code_exist_utils
)
from utils.data_utils import extract_code_blocks

class UTGenerateTool:
    global_memory: GlobalMemory = None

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
    
    @tool("get_all_memory_keys")
    @staticmethod
    def get_all_memory_keys() -> List[str]:
        """
        CrewAI Tool: Get All Global Memory Keys
        Retrieve all stored keys from global memory to understand available data, without any remote execution.
        
        Workflow:
        1. Access global memory instance.
        2. Collect and return all existing keys in global memory.
        
        Result Storage:
        No data modification, only read operation.
        
        Returns:
            List[str]: List of all keys stored in global memory.
        """
        return list(UTGenerateTool.global_memory.get_all_keys())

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
        return str(UTGenerateTool.global_memory.memory_retrieve(key))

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
        UTGenerateTool.global_memory.memory_store(key, value)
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
        return UTGenerateTool.global_memory.memory_exists(key)

    @tool("get_ut_code")
    @staticmethod
    async def get_ut_code()->str:
        """
        Retrieve and store reference UT code from the provided UT link.
        Fetches UT code from the stored link and saves it to global memory.
        """
        mem=UTGenerateTool.global_memory
        ut_link = mem.memory_retrieve("ut_link")
        ut_code_dict = await _get_code(url=ut_link)
        ut_code=ut_code_dict["code"]
        mem.memory_store("ref_ut_code",ut_code)
        return ut_code
    
    @tool("generate_ut")
    @staticmethod
    async def generate_ut() -> str:
        """
        Generate or rewrite unit test code based on reference code and context.
        Uses reference UT code or raw UT code to generate final formatted test code and stores it in memory.
        """
        mem=UTGenerateTool.global_memory
        method_name = mem.memory_retrieve("method_name")
        package_name = f"intel_{method_name}"
        if len(mem.memory_retrieve("ref_ut_code"))>0:
            ut_code = mem.memory_retrieve("ref_ut_code")
            ut_code_str = ",".join(f"{k}:{v}" for k, v in ut_code.items())
            ut_new_code_dict = await _rewrite_ut_code(
                ut_code=ut_code_str,
                method_name=method_name,
                package_name=package_name
            )
        else:
            ut_code = mem.memory_retrieve("raw_ut_code", "")
            utils_code = mem.memory_retrieve("utils_code", "")
            if utils_code:
                ut_new_code_dict = await _rewrite_ut_code_exist_utils(
                    ut_code=ut_code,
                    method_name=method_name,
                    package_name=package_name,
                    utils_code=utils_code
                )
            else:
                ut_new_code_dict = await _rewrite_ut_code(
                    ut_code=ut_code,
                    method_name=method_name,
                    package_name=package_name
                )

        ut_new_code = ut_new_code_dict["code"]
        print(ut_new_code)
        import pdb;pdb.set_trace()
        final_ut = UTGenerateTool._clean_code_markdown(ut_new_code)
        mem.memory_store("final_ut_code", final_ut)
        return "UT generated and stored in memory"
    
    