import traceback

from sympy import re

from refine_executor.tools.web_tool import clear_proxy_in_process,backup_proxy_in_process,restore_proxy_in_process
from refine_executor.tools.chatopenai import LLM_Callable
from refine_executor.tools.prompt_templates import PromptManager
from refine_executor.utils.data_utils import extract_code_blocks
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda,RunnablePassthrough,RunnableParallel

class InitCodeGenerator_new:
    def __init__(self,user_name,extension_name,method_name,package_name,kernel_name,setup_name,language,boot_actual_name):
        # proxy_backup={
        #     "http_proxy":"http://proxy-dmz.intel.com:912",
        #     "https_proxy":"http://proxy-dmz.intel.com:912"
        # }
        # proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
        # self.llm_model=LLM_Callable(
        #     base_url="https://api.zhizengzeng.com/v1/chat/completions",
        #     api_key="sk-zk2843553fc94eafe1db3be0db8ae588851664de0cca1af4",
        #     model_name="MiniMax-M2.7"
        # )._callable
        # self.rewrite_model=LLM_Callable(
        #     base_url="https://api.zhizengzeng.com/v1/chat/completions",
        #     api_key="sk-zk2843553fc94eafe1db3be0db8ae588851664de0cca1af4",
        #     model_name="MiniMax-M2.7"
        # )._callable
        # proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
        # proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
        self.llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )._callable
        self.rewrite_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )._callable
        self.user_name=user_name
        self.extension_name=extension_name
        self.method_name=method_name
        self.package_name=package_name
        self.kernel_name=kernel_name
        self.setup_name=setup_name
        self.language=language
        self.boot_actual_name=boot_actual_name
        self.prompt_manager=PromptManager(self.language)
        self.generate_no_memory_rag_prompt=""
        self.generate_no_memory_prompt=""
        self.generate_no_rag_prompt=""
        self.generate_prompt=""
        self.generate_prompt_ut_ref=self.prompt_manager.get_init_prompt_ut_ref()
        self.generate_prompt_ut_ref_general=self.prompt_manager.get_init_prompt_ut_ref_general()
        self.rewrite_prompt=self.prompt_manager.get_rewrite_prompt()
        self.rule_context=""

    def convert_result(self,text,result):
        res=extract_code_blocks(result)
        if len(res)>3:
            res=res[:3]
        return {
            "query":text,
            "text":result,
            "source_code":res[0],
            "extension_code":res[1],
            "setup_code":res[2]
        }

    def generate_no_memory_rag_code(self,text):
        retrieval_branches={}
        retrieval_branches["input"]=RunnablePassthrough()
        retrieval_chain=RunnableParallel(retrieval_branches)
        input_data={
            "input":text+self.rule_context
        }
        qa_chain=(
            retrieval_chain
            |RunnableLambda(lambda x:{
                "user_name":self.user_name,
                "boot_actual_name":self.boot_actual_name,
                "question":x["input"],
                "extension_name":self.extension_name,
                "method_name":self.method_name,
                "package_name":self.package_name,
                "kernel_name":self.kernel_name,
                "setup_name":self.setup_name
            })
            |self.generate_no_memory_rag_prompt
            |RunnableLambda(
                lambda x:{
                    "prompt":x.text if hasattr(x,"text") else str(x)
                }
            )
            |self.rewrite_prompt
            |self.rewrite_model
            |RunnableLambda(lambda x:{
                "inputs":x+self.rule_context if type(x)==str else x["inputs"]+self.rule_context
            })
            |self.llm_model
            |StrOutputParser()
        )
        result=qa_chain.invoke(input_data)
        return self.convert_result(text=text,result=result)

    def generate_no_memory_code(self,text,rag_text,rag_code):
        retrieval_branches={}
        retrieval_branches["input"]=RunnablePassthrough()
        retrieval_chain=RunnableParallel(retrieval_branches)
        input_data={
            "input":text+self.rule_context
        }
        qa_chain=(
            retrieval_chain
            |RunnableLambda(lambda x:{
                "user_name":self.user_name,
                "bool_actual_name":self.boot_actual_name,
                "related_content_text":rag_text,
                "related_content_code":rag_code,
                "question":x["input"],
                "extension_name":self.extension_name,
                "method_name":self.method_name,
                "package_name":self.package_name,
                "kernel_name":self.kernel_name,
                "setup_name":self.setup_name
            })
            |self.generate_no_memory_prompt
            |RunnableLambda(
                lambda x:{
                    "prompt":x.text if hasattr(x,"text") else str(x)
                }
            )
            |self.rewrite_prompt
            |self.rewrite_model
            |RunnableLambda(lambda x:{
                "inputs":x+self.rule_context if type(x)==str else x["inputs"]+self.rule_context
            })
            |self.llm_model
            |StrOutputParser()
        )
        result=qa_chain.invoke(input_data)
        return self.convert_result(text=text,result=result)

    def generate_no_rag_code(self,text,memory_text,memory_code):
        retrieval_branches={}
        retrieval_branches["input"]=RunnablePassthrough()
        retrieval_chain=RunnableParallel(retrieval_branches)
        input_data={
            "input":text+self.rule_context
        }
        qa_chain=(
            retrieval_chain
            |RunnableLambda(lambda x:{
                "user_name":self.user_name,
                "bool_actual_name":self.boot_actual_name,
                "related_memory_content":memory_text+memory_code,
                "question":x["input"],
                "history_summary":"",
                "personality":"",
                "extension_name":self.extension_name,
                "method_name":self.method_name,
                "package_name":self.package_name,
                "kernel_name":self.kernel_name,
                "setup_name":self.setup_name
            })
            |self.generate_no_rag_prompt
            |RunnableLambda(
                lambda x:{
                    "prompt":x.text if hasattr(x,"text") else str(x)
                }
            )
            |self.llm_model
            |StrOutputParser()
        )
        result=qa_chain.invoke(input_data)
        return self.convert_result(text=text,result=result)

    def generate_code(self,text,rag_text,rag_code,memory_text,memory_code):
        retrieval_branches={}
        retrieval_branches["input"]=RunnablePassthrough()
        retrieval_chain=RunnableParallel(retrieval_branches)
        input_data={
            "input":text+self.rule_context
        }
        qa_chain=(
            retrieval_chain
            |RunnableLambda(lambda x:{
                "user_name":self.user_name,
                "boot_actual_name":self.boot_actual_name,
                "related_memory_content":memory_text+memory_code,
                "related_content_text":rag_text,
                "related_content_code":rag_code,
                "question":x["input"],
                "history_summary":"",
                "personality":self.personality,
                "extension_name":self.extension_name,
                "method_name":self.method_name,
                "package_name":self.package_name,
                "kernel_name":self.kernel_name,
                "setup_name":self.setup_name
            })
            |self.generate_prompt
            |RunnableLambda(
                lambda x:{
                    "prompt":x.text if hasattr(x,"text") else str(x)
                }
            )
            |self.rewrite_prompt
            |self.rewrite_model
            |RunnableLambda(
                lambda x:{
                    "inputs":x+self.rule_context if type(x)==str else x["inputs"]+self.rule_context
                }
            )
            |self.llm_model
            |StrOutputParser()
        )
        result=qa_chain.invoke(input_data)
        return self.convert_result(text=text,result=result)
    

    def generate_code_ref_ut(self,text,ut_code,ref_kernel_code,kernel_ref_code,information,description):
        retrieval_branches={}
        retrieval_branches["input"]=RunnablePassthrough()
        retrieval_chain=RunnableParallel(retrieval_branches)
        qa_chain=(
            retrieval_chain
            |RunnableLambda(lambda x:{
                "user_name":self.user_name,
                "boot_actual_name":self.boot_actual_name,
                "question":text,
                "ut_code":ut_code,
                "ref_kernel_code":ref_kernel_code,
                "kernel_ref_code":kernel_ref_code,
                "extension_name":self.extension_name,
                "method_name":self.method_name,
                "package_name":self.package_name,
                "kernel_name":self.kernel_name,
                "setup_name":self.setup_name,
                "gcc_info":information["gcc_info"],
                "cpu_info":information["cpu_info"],
                "description":description
            })
            |self.generate_prompt_ut_ref
            |RunnableLambda(
                lambda x:{
                    "inputs":x.text+self.rule_context if hasattr(x,"text") else str(x)+self.self.rule_context
                }
            )
            |self.llm_model
            |StrOutputParser()
        )
        result=qa_chain.invoke("")
        return self.convert_result(text=text,result=result)
    
    def generate_code_ref_ut_general(self,text,ut_code,ref_code_format,kernel_ref_code,description,input,output):
        try:
            retrieval_branches={}
            retrieval_branches["input"]=RunnablePassthrough()
            retrieval_chain=RunnableParallel(retrieval_branches)
            qa_chain=(
                retrieval_chain
                |RunnableLambda(lambda x:{
                    "user_name":self.user_name,
                    "boot_actual_name":self.boot_actual_name,
                    "question":text,
                    "ut_code":ut_code,
                    "ref_code_format":ref_code_format,
                    "kernel_ref_code":kernel_ref_code,
                    "extension_name":self.extension_name,
                    "method_name":self.method_name,
                    "package_name":self.package_name,
                    "kernel_name":self.kernel_name,
                    "setup_name":self.setup_name,
                    "description":description,
                    "input":input,
                    "output":output
                })
                |self.generate_prompt_ut_ref_general
                |RunnableLambda(
                    lambda x:{
                        "inputs":x.text+self.rule_context if hasattr(x,"text") else str(x)+self.self.rule_context
                    }
                )
                |self.llm_model
                |StrOutputParser()
            )
            result=qa_chain.invoke("")
            import re
            result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
            import pdb;pdb.set_trace()
            return self.convert_result(text=text,result=result_1.strip())
        except Exception as e:
            traceback.print_exc()
            print(e)
            import pdb;pdb.set_trace()
        
    
    
async def _generate_init_code_ref_ut_general(query,description,ut_code,ref_code_format,kernel_ref_code,user_name,extension_name,method_name,package_name,kernel_name,setup_name,language,boot_actual_name,input,output):
    init_generator=InitCodeGenerator_new(user_name=user_name,extension_name=extension_name,method_name=method_name,package_name=package_name,kernel_name=kernel_name,setup_name=setup_name,language=language,boot_actual_name=boot_actual_name)
    result=init_generator.generate_code_ref_ut_general(text=query,ut_code=ut_code,ref_code_format=ref_code_format,kernel_ref_code=kernel_ref_code,description=description,input=input,output=output)
    return result