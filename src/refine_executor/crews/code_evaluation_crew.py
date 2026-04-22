import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.code_evaluation_tool import CodeEvaluationTool

@CrewBase
class CodeEvaluationCrew:
    agents_config="config/code_evaluation_agents.yaml"
    tasks_config="config/code_evaluation_tasks.yaml"
    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty" 
    )
    
    def __init__(self, tree_memory, execution_config: dict = None):
        """
        初始化时注入全局树内存和执行配置
        """
        self.tree_memory = tree_memory
        CodeEvaluationTool.global_memory = tree_memory
        if execution_config:
            CodeEvaluationTool.execution_config.update(execution_config)

    @agent
    def code_evaluation_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["code_evaluation_agent"],
            tools=[
                CodeEvaluationTool.get_intel_kernel_files,
                CodeEvaluationTool.llm_static_analysis_and_evaluate,
                CodeEvaluationTool.evaluate_compile,
                CodeEvaluationTool.evaluate_correctness,
                CodeEvaluationTool.evaluate_performance,
                CodeEvaluationTool.save_full_evaluation_report
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            cache_function=False
        )

    @task
    def get_kernel_files_task(self) -> Task:
        return Task(
            config=self.tasks_config["get_kernel_files_task"],
            agent=self.code_evaluation_agent()
        )

    @task
    def static_analysis_task(self) -> Task:
        return Task(
            config=self.tasks_config["static_analysis_task"],
            agent=self.code_evaluation_agent(),
            context=[self.get_kernel_files_task()]
        )

    @task
    def compile_evaluation_task(self) -> Task:
        return Task(
            config=self.tasks_config["compile_evaluation_task"],
            agent=self.code_evaluation_agent(),
            context=[self.get_kernel_files_task(), self.static_analysis_task()]
        )

    @task
    def correctness_evaluation_task(self) -> Task:
        return Task(
            config=self.tasks_config["correctness_evaluation_task"],
            agent=self.code_evaluation_agent(),
            context=[self.get_kernel_files_task(), self.compile_evaluation_task()]
        )

    @task
    def performance_evaluation_task(self) -> Task:
        return Task(
            config=self.tasks_config["performance_evaluation_task"],
            agent=self.code_evaluation_agent(),
            context=[self.get_kernel_files_task(), self.compile_evaluation_task(), self.correctness_evaluation_task()]
        )

    @task
    def save_full_report_task(self) -> Task:
        return Task(
            config=self.tasks_config["save_full_report_task"],
            agent=self.code_evaluation_agent(),
            context=[
                self.static_analysis_task(),
                self.compile_evaluation_task(),
                self.correctness_evaluation_task(),
                self.performance_evaluation_task()
            ]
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