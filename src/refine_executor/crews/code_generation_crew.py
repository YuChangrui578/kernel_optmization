import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from tools.code_generation_toot import CodeGenerationTool

@CrewBase
class CodeGenerationCrew:
    agents_config="config/code_generate_agents.yaml"
    tasks_config="config/code_generate_tasks.yaml"
    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty" 
    )

    def __init__(self, tree_memory):
        """
        初始化时注入全局树内存
        """
        self.tree_memory = tree_memory
        CodeGenerationTool.global_memory = tree_memory

    @agent
    def code_generation_agent(self) -> Agent:
        """
        代码生成智能体：只应用单个优化
        """
        base_config = self.agents_config["code_generation_agent"]
        return Agent(
            role=base_config["role"],
            goal=base_config["goal"] + " - APPLY EXACTLY ONE OPTIMIZATION",
            backstory=base_config["backstory"],
            tools=[
                CodeGenerationTool.get_code_and_single_final_plan,
                CodeGenerationTool.llm_generate_single_optimized_code,
                CodeGenerationTool.validate_single_optimization_result,
                CodeGenerationTool.rollback_to_parent_version,
                CodeGenerationTool.save_single_optimized_code
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def generate_single_optimized_code_task(self) -> Task:
        base_config = self.tasks_config["code_generation_task"]
        return Task(
            description=base_config["description"] + " - APPLY ONLY ONE OPTIMIZATION",
            expected_output=base_config["expected_output"] + " - SINGLE OPTIMIZATION ONLY",
            agent=self.code_generation_agent()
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