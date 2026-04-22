import sys
import os



root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.init_generate_tool.first_code_generation_tool import FirstCodeGenerationTool
from refine_executor.tools.memory_tool import GlobalMemory

@CrewBase
class CodeInitGenerationCrew:
    agents_config = "config/code_init_generate_agents.yaml"
    tasks_config = "config/code_init_generate_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory):
        self.global_memory = global_memory
        FirstCodeGenerationTool.global_memory = global_memory

    @agent
    def generate_init_code_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["generate_init_code_agent"],
            tools=[
                FirstCodeGenerationTool.generate_initial_kernel_package,
                FirstCodeGenerationTool.has_existing_code,
                FirstCodeGenerationTool.set_to_memory,
                FirstCodeGenerationTool.get_from_memory,
                FirstCodeGenerationTool.exists_in_memory,
                FirstCodeGenerationTool.get_all_memory_keys
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def generate_init_code(self) -> Task:
        return Task(
            config=self.tasks_config["generate_init_code_task"],
            agent=self.generate_init_code_agent()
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