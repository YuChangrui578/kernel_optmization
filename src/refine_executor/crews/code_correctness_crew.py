import sys
import os


root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.general_tool.correctness_tool import CodeCorrectnessTool
from refine_executor.tools.memory_tool import GlobalMemory

@CrewBase
class CodeCorrectnessCrew:
    agents_config = "config/correctness_agents.yaml"
    tasks_config = "config/correctness_tasks.yaml"

    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty"
    )

    def __init__(self, global_memory: GlobalMemory):
        self.global_memory = global_memory
        CodeCorrectnessTool.global_memory = global_memory

    @agent
    def correctness_verification_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["correctness_verification_agent"],
            tools=[
                CodeCorrectnessTool.store_ut_code,
                CodeCorrectnessTool.run_ut_code,
                CodeCorrectnessTool.get_all_memory_keys,
                CodeCorrectnessTool.get_from_memory,
                CodeCorrectnessTool.set_to_memory,
                CodeCorrectnessTool.exists_in_memory,
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )


    @task
    def run_ut_code(self) -> Task:
        return Task(
            config=self.tasks_config["correctness_verification_task"],
            agent=self.correctness_verification_agent()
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