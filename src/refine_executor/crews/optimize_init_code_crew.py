import sys
import os



root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.init_generate_tool.first_optimize_tool import FirstOptimizeTool
from refine_executor.tools.memory_tool import GlobalMemory

@CrewBase
class CodeOptimizeInitCrew:
    agents_config = "config/optimize_init_agents.yaml"
    tasks_config = "config/optimize_init_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory,optimize_type:str):
        self.global_memory = global_memory
        self.optimize_type = optimize_type
        FirstOptimizeTool.global_memory = global_memory
        FirstOptimizeTool.optimize_type = optimize_type
        FirstOptimizeTool.global_memory.memory_store("optimize_type",optimize_type)

    @agent
    def optimize_code_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["optimize_code_agent"],
            tools=[
                FirstOptimizeTool().execute_optimize,
                # 辅助工具
                FirstOptimizeTool().get_iteration_status,
                FirstOptimizeTool().get_all_memory_keys,
                FirstOptimizeTool().get_from_memory,
                FirstOptimizeTool().set_to_memory,
                FirstOptimizeTool().exists_in_memory
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def smart_optimize_task(self) -> Task:
        return Task(
            config=self.tasks_config["smart_optimize_task"],
            agent=self.optimize_code_agent()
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