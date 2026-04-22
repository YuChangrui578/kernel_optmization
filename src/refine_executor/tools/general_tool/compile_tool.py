from crewai.tools import tool
from ..remote_evaluation_tool import GeneralEvaluator

from ..memory_tool import GlobalMemory
from ..chatopenai import LLM_Callable

class CodeCompileTool:
    """
    【纯编译执行模块】
    职责：仅上传代码、仅执行编译
    不包含：任何refine、任何修复、任何优化
    """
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
        return list(CodeCompileTool.global_memory.get_all_keys())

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
        return str(CodeCompileTool.global_memory.memory_retrieve(key))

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
        CodeCompileTool.global_memory.memory_store(key, value)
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
        return CodeCompileTool.global_memory.memory_exists(key)

    @tool("store_code_to_remote")
    def store_code_to_remote():
        """仅上传代码到远程，无任何逻辑处理"""
        mem = CodeCompileTool.global_memory
        source_code = mem.memory_retrieve("source_code")
        extension_code = mem.memory_retrieve("extension_code")
        setup_code = mem.memory_retrieve("setup_code")
        method_name = mem.memory_retrieve("method_name")
        
        executor = GeneralEvaluator(
            host=mem.memory_retrieve("remote_host"),
            user_name=mem.memory_retrieve("remote_user"),
            password=mem.memory_retrieve("remote_pwd")
        )
        
        return executor.store_code(
            source_code=source_code,
            extension_code=extension_code,
            setup_code=setup_code,
            kernel_name=f"intel_{method_name}_kernel.cpp",
            extension_name=f"{method_name}_extension.cpp",
            setup_name="setup.py",
            remote_folder=mem.memory_retrieve("remote_folder")
        )

    @tool("compile_loop")
    @staticmethod
    async def compile_loop():
        """仅执行远程编译，保存结果到内存，无任何修复"""
        mem = CodeCompileTool.global_memory
        executor = GeneralEvaluator(
            host=mem.memory_retrieve("remote_host"),
            user_name=mem.memory_retrieve("remote_user"),
            password=mem.memory_retrieve("remote_pwd")
        )
        result = executor.evaluate_compile(remote_folder=mem.memory_retrieve("remote_folder"))
        mem.memory_store("compile_result", result)
        return result