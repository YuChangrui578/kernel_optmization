from refine_executor.tools.web_tool import backup_proxy_in_process, clear_proxy_in_process, restore_proxy_in_process

from .analyzer import RecursiveCallChainAnalyzer
from .analyzer_new import SenmanticAnalyzer
from refine_executor.tools.chatopenai import LLM_Callable
from refine_executor.tools.prompt_templates import PromptManager
import json
from langchain_core.runnables import RunnableLambda,RunnablePassthrough,RunnableParallel
from langchain_core.output_parsers import StrOutputParser

class scan_repo:
    def __init__(self,repo_root,kernel_name,language:str="en",max_full_chains:int=5):
        self.repo_root=repo_root
        self.analyzer=RecursiveCallChainAnalyzer(repo_root=repo_root)
        self.language=language
        self.kernel_name=kernel_name
        self.max_full_chains=max_full_chains
        self.llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.prompt_manager=PromptManager(language=self.language)
        self.generate_chains_prompt=self.prompt_manager.get_chain_context_prompt()
        self._build_all_chain()
        if self.language=="en":
            self._build_multi_chain_context_en()
        else:
            self._build_multi_chain_context_cn()
    
    def _build_all_chain(self):
        self.analyzer.analyze_repo()
        self.analyzer.trace_all_call_chains(self.kernel_name,max_full_chains=self.max_full_chains)
        self.analyzer.print_call_chains()
        if not self.analyzer.all_call_chains:
            print("\n No valid model call chains found")
            self.all_chains=None
        else:
            self.all_chains=self.analyzer.all_call_chains
            self.func_defs=self.analyzer.func_defs

    def _build_multi_chain_context_cn(self):
        kernel_def=self.func_defs.get(self.kernel_name,("","",[]))
        self.kernel_file,self.kernel_code,self.kernel_params=kernel_def

        self.chain_context=""
        for idx, chain in enumerate(self.all_chains):
            chain_path = " → ".join(chain["chain"])
            self.chain_context += f"\n### 调用链 {idx+1}: {chain_path}"
            self.chain_context += f"\n结束类型: {chain['end_type']}"
            for func_name in chain["chain"]:
                func_def = self.func_defs.get(func_name, ("未知文件", "", []))
                func_file, func_code, func_params = func_def
                self.chain_context += f"\n#### 函数: {func_name}"
                self.chain_context += f"\n定义文件: {func_file}"
                self.chain_context += f"\n参数列表: {', '.join(func_params)}"
                self.chain_context += f"\n代码:\n{func_code if func_code else '无代码'}"
            self.chain_context += "\n#### 参数映射（Kernel → 最终调用者）:"
            if chain["param_mappings"]:
                for mapping in chain["param_mappings"]:
                    self.chain_context += f"\n- 层级{mapping['level']}: {mapping['called_param']} ← {mapping['call_arg']} " \
                                 f"(调用位置: {mapping['call_file']}:{mapping['call_line']})"
            else:
                self.chain_context += "\n- 无参数映射"
        return 
    
    def _build_multi_chain_context_en(self):
        kernel_def = self.func_defs.get(self.kernel_name, ("", "", []))
        self.kernel_file,self.kernel_code,self.kernel_params=kernel_def

        self.chain_context = ""
        for idx, chain in enumerate(self.all_chains):
            chain_path = " → ".join(chain["chain"])
            self.chain_context += f"\n### Call Chain {idx+1}: {chain_path}"
            self.chain_context += f"\nEnd Type: {chain['end_type']}"
            
            for func_name in chain["chain"]:
                func_def = self.func_defs.get(func_name, ("Unknown File", "", []))
                func_file, func_code, func_params = func_def
                self.chain_context += f"\n#### Function: {func_name}"
                self.chain_context += f"\nDefinition File: {func_file}"
                self.chain_context += f"\nParameter List: {', '.join(func_params)}"
                self.chain_context += f"\nCode:\n{func_code if func_code else 'No code available'}"
            
            self.chain_context += "\n#### Parameter Mapping (Kernel → Final Caller):"
            if chain["param_mappings"]:
                for mapping in chain["param_mappings"]:
                    self.chain_context += f"\n- Level {mapping['level']}: {mapping['called_param']} ← {mapping['call_arg']} " \
                                    f"(Call Location: {mapping['call_file']}:{mapping['call_line']})"
            else:
                self.chain_context += "\n- No parameter mappings"
    
    def validate_and_save_result(self,llm_result,output_file):
        if not llm_result or "params" not in llm_result:
            print("解析结果无效")
            return False
        for param in llm_result["params"]:
            if not param.get("kernel_param") or not param.get("chains"):
                print(f"参数{param.get('kernel_param')}解析不完整")
                continue

        with open(output_file,"w",encoding="utf-8") as f:
            json.dump(llm_result,f,ensure_ascii=False,indent=2)
        print(f"解析结果保存至{output_file}")
        return True
    
    def generate_chains(self):
        prompt=self.generate_chains_prompt.format(
            kernel_name=self.kernel_name,
            kernel_file=self.kernel_file,
            kernel_params=",".join(self.kernel_params),
            kernel_code=self.kernel_code if self.kernel_code else "No code",
            chain_context=self.chain_context
        )
        result=self.llm_model.invoke(prompt)
        import pdb;pdb.set_trace()
        if result.startswith("```json"):
            result=result[7:-3].strip()
        return json.loads(result)


class scan_repo_new:
    def __init__(self,repo_root,kernel_name,language:str="en",max_full_chains:int=5):
        self.repo_root=repo_root
        self.analyzer=SenmanticAnalyzer(repo_root=repo_root)
        self.language=language
        self.kernel_name=kernel_name
        self.max_full_chains=max_full_chains
        self.llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.prompt_manager=PromptManager(language=self.language)
        self.generate_chains_prompt=self.prompt_manager.get_chain_context_prompt()
    
    def generate_chains(self,target_class=None):
        print("[1/3] Scanning repository...")
        
        self.analyzer.analyze_repo()

        print("[2/3] Tracing semantic call chains...")
        self.analyzer.trace_full_semantic(self.kernel_name,target_class=target_class)
        import pdb;pdb.set_trace()
        print("[3/3] Running LLM analysis...")
        prompt,code = self.analyzer.build_semantic_prompt(self.kernel_name)
        print(prompt)
        import pdb;pdb.set_trace()
        result=self.llm_model.invoke(prompt)
        if result.startswith("```json"):
            result=result[8:-4].strip()
        if result:
            with open("kernel_semantic_analysis.json", "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print("\n✅ SUCCESS! Result saved to kernel_semantic_analysis.json")
            print("\n===== KERNEL INPUT/OUTPUT ANALYSIS =====")
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print("\n❌ FAILED")
        return json.loads(result),code
            