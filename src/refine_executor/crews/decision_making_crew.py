import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from crewai import Agent,Crew,Process,Task
from crewai.project import CrewBase,agent,crew,task
from crewai.llm import LLM
from refine_executor.tools.optimization_points_tool import OptimizationPointsTool
from refine_executor.tools.decision_making_tool import DecisionMakingTool
from const import FIXED_OPTIMIZATION_STEPS

@CrewBase
class DecisionMakerCrew:
    agents_config="config/decision_making_agents.yaml"
    tasks_config="config/decision_making_tasks.yaml"
    llm = LLM(
        model="your-local-model",
        base_url="http://10.54.34.78:30001/v1",
        api_key="empty" 
    )

    def __init__(self, tree_memory, max_debate_rounds: int = 3):
        """
        初始化时注入全局树内存和可用优化方向列表
        """
        self.tree_memory = tree_memory
        self.available_steps = FIXED_OPTIMIZATION_STEPS
        self.max_debate_rounds = max_debate_rounds
        
        # 注入到工具
        OptimizationPointsTool.global_memory = tree_memory
        OptimizationPointsTool.available_optimization_steps = self.available_steps
        DecisionMakingTool.global_memory = tree_memory
        DecisionMakingTool.available_optimization_steps = self.available_steps

    @agent
    def optimization_proponent_agent(self) -> Agent:
        """
        正方：优化提案与辩护Agent
        """
        base_config = self.agents_config["optimization_proponent_agent"]
        return Agent(
            role=base_config["role"],
            goal=base_config["goal"].format(fixed_steps=self.available_steps),
            backstory=base_config["backstory"],
            tools=[
                OptimizationPointsTool.get_full_evaluation_context,
                OptimizationPointsTool.llm_propose_single_best_optimization,
                OptimizationPointsTool.save_proposal_with_debate_history,
                OptimizationPointsTool.defend_proposal_with_data
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=10
        )

    @agent
    def optimization_critic_agent(self) -> Agent:
        """
        反方：优化批判与质疑Agent
        """
        base_config = self.agents_config["optimization_critic_agent"]
        return Agent(
            role=base_config["role"],
            goal=base_config["goal"].format(fixed_steps=self.available_steps),
            backstory=base_config["backstory"],
            tools=[
                DecisionMakingTool.get_proposal_and_evaluation_report,
                DecisionMakingTool.get_full_debate_history,
                DecisionMakingTool.llm_raise_structured_objections,
                DecisionMakingTool.llm_review_revised_proposal,
                DecisionMakingTool.make_final_arbitration,
                DecisionMakingTool.save_final_decision_with_debate
            ],
            llm=self.llm,
            verbose=True,
            allow_delegation=False,
            max_iter=10
        )
    @task
    def initial_proposal_task(self) -> Task:
        base_config = self.tasks_config["initial_proposal_task"]
        return Task(
            description=base_config["description"].format(fixed_steps=self.available_steps),
            expected_output=base_config["expected_output"],
            agent=self.optimization_proponent_agent()
        )

    @task
    def first_round_objection_task(self) -> Task:
        base_config = self.tasks_config["first_round_objection_task"]
        return Task(
            description=base_config["description"],
            expected_output=base_config["expected_output"],
            agent=self.optimization_critic_agent(),
            context=[self.initial_proposal_task()]
        )

    @task
    def defense_and_revision_task(self) -> Task:
        base_config = self.tasks_config["defense_and_revision_task"]
        return Task(
            description=base_config["description"],
            expected_output=base_config["expected_output"],
            agent=self.optimization_proponent_agent(),
            context=[self.initial_proposal_task(), self.first_round_objection_task()]
        )

    @task
    def second_round_review_task(self) -> Task:
        base_config = self.tasks_config["second_round_review_task"]
        return Task(
            description=base_config["description"],
            expected_output=base_config["expected_output"],
            agent=self.optimization_critic_agent(),
            context=[self.initial_proposal_task(), self.first_round_objection_task(), self.defense_and_revision_task()]
        )

    @task
    def final_decision_task(self) -> Task:
        base_config = self.tasks_config["final_decision_task"]
        return Task(
            description=base_config["description"],
            expected_output=base_config["expected_output"],
            agent=self.optimization_critic_agent(),
            context=[
                self.initial_proposal_task(),
                self.first_round_objection_task(),
                self.defense_and_revision_task(),
                self.second_round_review_task()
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