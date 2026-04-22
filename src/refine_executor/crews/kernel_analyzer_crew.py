from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.llm import LLM
import sys
import os



root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)
from refine_executor.tools.memory_tool import GlobalMemory
from refine_executor.tools.init_generate_tool.kernel_analyzer_tool import KernelAnalyzeTool

@CrewBase
class KernelAnalyzerCrew:
    agents_config = "config/analyze_agents.yaml"
    tasks_config = "config/analyze_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory):
        self.global_memory = global_memory
        KernelAnalyzeTool.global_memory = global_memory

    @agent
    def kernel_analyzer_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["kernel_analyzer_agent"],
            tools=[
                KernelAnalyzeTool.scan_or_fetch_kernel_code,
                KernelAnalyzeTool.parse_kernel_input_output,
                KernelAnalyzeTool.get_all_memory_keys,
                KernelAnalyzeTool.set_to_memory,
                KernelAnalyzeTool.get_from_memory,
                KernelAnalyzeTool.exists_in_memory

            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def inspect_memory_keys_task(self) -> Task:
        return Task(
            config=self.tasks_config["inspect_memory_keys_task"],
            agent=self.kernel_analyzer_agent()
        )

    @task
    def scan_or_fetch_kernel_task(self) -> Task:
        return Task(
            config=self.tasks_config["scan_or_fetch_kernel_task"],
            agent=self.kernel_analyzer_agent(),
            context=[self.inspect_memory_keys_task()]
        )

    @task
    def parse_kernel_input_output_task(self) -> Task:
        return Task(
            config=self.tasks_config["parse_kernel_input_output_task"],
            agent=self.kernel_analyzer_agent(),
            context=[self.scan_or_fetch_kernel_task()]
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            stream=True
        )