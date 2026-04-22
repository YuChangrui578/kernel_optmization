from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.llm import LLM
import sys
import os



root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)
from refine_executor.tools.memory_tool import GlobalMemory
from refine_executor.tools.init_generate_tool.ut_generation_tool import UTGenerateTool

@CrewBase
class UTGeneratorCrew:
    agents_config = "config/ut_agents.yaml"
    tasks_config = "config/ut_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory):
        self.global_memory = global_memory
        UTGenerateTool.global_memory = global_memory

    @agent
    def ut_generator_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["ut_generator_agent"],
            tools=[
                UTGenerateTool.generate_ut,
                UTGenerateTool.get_ut_code,
                UTGenerateTool.set_to_memory,
                UTGenerateTool.get_from_memory,
                UTGenerateTool.exists_in_memory,
                UTGenerateTool.get_all_memory_keys
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def inspect_ut_memory_task(self) -> Task:
        return Task(
            config=self.tasks_config["inspect_ut_memory_task"],
            agent=self.ut_generator_agent()
        )
    
    @task
    def get_ut_code_task(self) -> Task:
        return Task(
            config=self.tasks_config["get_ut_code_task"],
            agent=self.ut_generator_agent(),
            context=[self.inspect_ut_memory_task()]
        )

    @task
    def generate_ut_task(self) -> Task:
        return Task(
            config=self.tasks_config["generate_ut_task"],
            agent=self.ut_generator_agent(),
            context=[self.get_ut_code_task()]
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