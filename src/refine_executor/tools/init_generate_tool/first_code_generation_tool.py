from crewai.tools import tool
from ..remote_evaluation_tool import GeneralEvaluator
from ..memory_tool import GlobalMemory
from ..chatopenai import LLM_Callable
from ..mcp_tools import _generate_init_code_ref_ut_general

class FirstCodeGenerationTool:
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
        return list(FirstCodeGenerationTool.global_memory.get_all_keys())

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
        return str(FirstCodeGenerationTool.global_memory.memory_retrieve(key))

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
        FirstCodeGenerationTool.global_memory.memory_store(key, value)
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
        return FirstCodeGenerationTool.global_memory.memory_exists(key)


    @tool("generate_initial_kernel_package")
    @staticmethod
    async def generate_initial_kernel_package():
        """CrewAI Tool: Generate Initial Kernel Code Package
        Read all necessary configurations from global memory, call the underlying generation interface, generate a complete kernel code package, and store the result in global memory.

        Generated Content:
        - source_code: Kernel source code
        - extension_code: Extension code
        - setup_code: Setup code
        - Other related kernel files

        Result Storage:
        The generated code package is stored in the "code_dict" key of global memory in the form of a dictionary for subsequent compilation and testing processes.

        Returns:
            str: Status prompt for completed code generation"""
        mem = FirstCodeGenerationTool.global_memory
        m = mem.memory_retrieve
        result = await _generate_init_code_ref_ut_general(
            query=m("human_question"),
            description=m("kernel_description"),
            ut_code=m("final_ut_code"),
            ref_code_format=m("raw_ref_code"),
            kernel_ref_code=m("raw_kernel_code"),
            user_name="changrui",
            extension_name=f"{m('method_name')}_extension.cpp",
            package_name=f"intel_{m('method_name')}",
            method_name=m("method_name"),
            kernel_name=f"intel_{m('method_name')}_kernel.cpp",
            setup_name="setup.py",
            boot_actual_name="changrui",
            language="en",
            input=m("formatted_inputs"),
            output=m("formatted_outputs")
        )
        mem.memory_store("source_code", result["source_code"])
        mem.memory_store("extension_code", result["extension_code"])
        mem.memory_store("setup_code", result["setup_code"])
        return "Initial code generated"
    
    @tool("has_existing_code")
    @staticmethod
    def has_existing_code() -> bool:
        """
        CrewAI Tool: Check if kernel source code exists in global memory
        Used to determine whether it is necessary to regenerate the initial code package, avoid repeated generation, and improve process efficiency.

        Returns:
            bool: 
                True - source_code already exists in global memory (code exists)
                False - source_code does not exist in global memory (code needs to be generated)
        """
        return FirstCodeGenerationTool.global_memory.memory_exists("source_code")