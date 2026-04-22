import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.general_tool.compile_tool import CodeCompileTool
from refine_executor.tools.memory_tool import GlobalMemory

@CrewBase
class CodeCompileCrew:
    agents_config = "config/compile_agents.yaml"
    tasks_config = "config/compile_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory):
        self.global_memory = global_memory
        CodeCompileTool.global_memory = global_memory

    @agent
    def compile_code_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["compile_code_agent"],
            tools=[
                CodeCompileTool.compile_loop,
                CodeCompileTool.store_code_to_remote,
                CodeCompileTool.exists_in_memory,
                CodeCompileTool.get_from_memory,
                CodeCompileTool.set_to_memory,
                CodeCompileTool.get_all_memory_keys
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )
    
    @task
    def compile_code(self) -> Task:
        return Task(
            config=self.tasks_config["compile_iteration_task"],
            agent=self.compile_code_agent()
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