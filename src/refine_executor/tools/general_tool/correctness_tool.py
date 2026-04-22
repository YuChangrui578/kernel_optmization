from crewai.tools import tool
from ..remote_evaluation_tool import GeneralEvaluator
from ..memory_tool import GlobalMemory
from ..chatopenai import LLM_Callable

class CodeCorrectnessTool:
    """
    【纯正确性测试执行模块】
    职责：仅上传UT、仅运行UT、返回结果
    不包含：任何优化、任何修复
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
        return list(CodeCorrectnessTool.global_memory.get_all_keys())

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
        return str(CodeCorrectnessTool.global_memory.memory_retrieve(key))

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
        CodeCorrectnessTool.global_memory.memory_store(key, value)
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
        return CodeCorrectnessTool.global_memory.memory_exists(key)

    @tool("store_ut_code")
    def store_ut_code():
        """
        CrewAI Tool: Upload Code to Remote Server
        Upload source code, extension code and setup code from global memory to the specified remote folder, without any logical processing or modification.
        
        Returns:
            Result of code upload operation, indicating whether the upload is successful.
        """
        mem = CodeCorrectnessTool.global_memory
        ut_code = CodeCorrectnessTool.clean_markdown(mem.memory_retrieve("final_ut_code"))
        
        executor = GeneralEvaluator(
            host=mem.memory_retrieve("remote_host"),
            user_name=mem.memory_retrieve("remote_user"),
            password=mem.memory_retrieve("remote_pwd")
        )
        
        res = executor.store_ut_code(ut_code=ut_code, remote_ut_path=mem.memory_retrieve("remote_ut_path"))
        mem.memory_store("final_ut_code", ut_code)
        return res

    @tool("run_ut_code")
    def run_ut_code():
        """
        CrewAI Tool: Execute Remote Compilation
        Perform remote compilation on the uploaded code in the specified remote folder, store the compilation result in global memory, without any repair or optimization operations.
        
        Result Storage:
        The compilation result is stored in the "compile_result" key of global memory for subsequent process judgment.
        
        Returns:
            The result of the remote compilation, including compilation status and error information (if any).
        """
        mem = CodeCorrectnessTool.global_memory
        executor = GeneralEvaluator(
            host=mem.memory_retrieve("remote_host"),
            user_name=mem.memory_retrieve("remote_user"),
            password=mem.memory_retrieve("remote_pwd")
        )
        
        res = executor.run_ut_code(ut_file_new=mem.memory_retrieve("remote_ut_path"))
        res["error"] = CodeCorrectnessTool.clean_markdown(res["error"])
        if not res["flag"]:
            mem.memory_store("ut_run", res)
        return res