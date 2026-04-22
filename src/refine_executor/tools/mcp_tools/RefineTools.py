import sys
import os

from sympy import re

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)
from refine_executor.tools.chatopenai import LLM_Callable
from refine_executor.tools.prompt_templates import PromptManager
from refine_executor.utils.data_utils import extract_code_blocks
from refine_executor.tools.web_tool import backup_proxy_in_process,restore_proxy_in_process,clear_proxy_in_process

class RefineCodeGenerator:
    def __init__(self,extension_name,method_name,setup_name,kernel_name,package_name,information):
        self.compile_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.correctness_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.performance_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.review_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
        self.language="en"
        self.prompt_manager=PromptManager(language=self.language)
        self.compile_refine_prompt=self.prompt_manager.get_compile_prompt()
        self.compile_refine_prompt_general=self.prompt_manager.get_compile_prompt_general()
        self.correctness_refine_prompt=self.prompt_manager.get_correctness_prompt()
        self.correctness_refine_prompt_general=self.prompt_manager.get_correctness_prompt_general()
        self.performance_refine_prompt=self.prompt_manager.get_performance_prompt()
        self.refine_simple_prompt=self.prompt_manager.get_refine_simple_prompt()
        self.extension_name=extension_name
        self.method_name=method_name
        self.setup_name=setup_name
        self.kernel_name=kernel_name
        self.package_name=package_name
        self.information=information
        self.rule_context=f"The output shall only contain the contents of three code files: one corresponding to {self.kernel_name}, one to {self.extension_name}, and another to {self.setup_name}. Do not output any other code content and output them in the following order: {self.kernel_name}, {self.extension_name}, {self.setup_name}. For the Python extension method obtained after final compilation, the input matrices are all of 1024×1024 dimension (Matrix A: 1024×1024, Matrix B: 1024×1024) with the 32-bit single-precision floating-point (float32) data type, and the output matrix is also 1024×1024 (Matrix C: 1024×1024) with the same float32 data type."

    def compile_refine(self,text,history_source_code,history_extension_code,history_setup_code,feedback):
        prompt=self.compile_refine_prompt.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            feedback=feedback,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            information=self.information
        )
        prompt=prompt+self.rule_context
        result=self.compile_model.invoke(prompt)
        return self.convert_result(result=result,text=text)
    
    def compile_refine_general(self,text,history_source_code,history_extension_code,history_setup_code,feedback,description,input,output):
        prompt_template=self.compile_refine_prompt_general
        prompt=prompt_template.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            feedback=feedback,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            description=description,
            input=input,
            output=output
        )
        # proxy_backup={
        #     "http_proxy":"http://proxy-dmz.intel.com:912",
        #     "https_proxy":"http://proxy-dmz.intel.com:912"
        # }
        # proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
        result=self.compile_model.invoke(prompt)
        # proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
        # proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
        import re
        result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
        return self.convert_result(result=result_1.strip(),text=text)

    def correctness_refine(self,text,history_source_code,history_extension_code,history_setup_code,review):
        prompt=self.correctness_refine_prompt.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,    
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            information=self.information,
            review=review
        )
        result=self.correctness_model.invoke(prompt)
        return self.convert_result(result=result,text=text)
    
    def correctness_refine_general(self,text,history_source_code,history_extension_code,history_setup_code,review,ut_code,kernel_ref_code,description,input,output):
        prompt=self.correctness_refine_prompt_general.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,    
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            review=review,
            ut_code=ut_code,
            kernel_ref_code=kernel_ref_code,
            description=description,
            input=input,
            output=output 
        )
        result=self.correctness_model.invoke(prompt)
        import re
        result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
        return self.convert_result(result=result_1.strip(),text=text)
    
    def refine_simple(self,text,history_source_code,history_extension_code,history_setup_code,description,input,output):
        prompt=self.refine_simple_prompt.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,    
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            description=description,
            input=input,
            output=output
        )
        result=self.performance_model.invoke(prompt)
        return self.convert_result(result=result,text=text)


    def performance_refine(self,text,history_source_code,history_extension_code,history_setup_code,l1_dcache_hit_rate_kernel,llc_hit_rate_kernel,cache_miss_rate_kernel,l1_dcache_hit_rate_torch,llc_hit_rate_torch,cache_miss_rate_torch,review):
        prompt=self.performance_refine_prompt.format(
            history_source_code=history_source_code,
            history_extension_code=history_extension_code,
            history_setup_code=history_setup_code,
            extension_name=self.extension_name,
            method_name=self.method_name,
            setup_name=self.setup_name,
            kernel_name=self.kernel_name,
            package_name=self.package_name,
            l1_dcache_hit_rate_kernel=l1_dcache_hit_rate_kernel,
            llc_hit_rate_kernel=llc_hit_rate_kernel,
            cache_miss_rate_kernel=cache_miss_rate_kernel,
            l1_dcache_hit_rate_torch=l1_dcache_hit_rate_torch,
            llc_hit_rate_torch=llc_hit_rate_torch,
            cache_miss_rate_torch=cache_miss_rate_torch,
            review=review,
            information=self.information
        )
        result=self.performance_model.invoke(prompt)
        return self.convert_result(result=result,text=text)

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

    def refine(self,history):
        history_res=history[-1]
        history_source_code="source_code:"+str(history_res["attempts"][-1]["source_code"])
        history_extension_code="extension_code:"+str(history_res["attempts"][-1]["extension_code"])
        history_setup_code="setup_code:"+str(history_res["attempts"][-1]["setup_code"])
        text=history_res["attempts"][-1]["query"]
        if history_res["attempts"][-1]["evaluation"]["flag_complile"]==False:
            print(1)
            feedback="but exist bug:"+str(history_res["attempts"][-1]["evaluation"].get("feedback"))+"\n"
            result=self.compile_refine(text=text,history_source_code=history_setup_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,feedback=feedback)
        elif history_res["attempts"][-1]["evaluation"]["flag_correctness"]==False:
            print(2)
            review=self.review_model(inputs=f"Evaluate the correctness of the following code.{history_source_code}")
            result=self.correctness_refine(text=text,history_source_code=history_source_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,review=review)
        else:
            print(3)
            l1_dcache_hit_rate_kernel=history_res["attempts"][-1]["evaluation"]["kernel"]["l1_dcache_hit_rate"]
            llc_hit_rate_kernel=history_res["attempts"][-1]["evaluation"]["kernel"]["llc_hit_rate"]
            cache_miss_rate_kernel=history_res["attempts"][-1]["evaluation"]["kernel"]["cache_miss_rate"]
            l1_dcache_hit_rate_torch=history_res["attempts"][-1]["evaluation"]["torch"]["l1_dcache_hit_rate"]
            llc_hit_rate_torch=history_res["attempts"][-1]["evaluation"]["torch"]["llc_hit_rate"]
            cache_miss_rate_torch=history_res["attempts"][-1]["evaluation"]["torch"]["cache_miss_rate"]
            review=self.review_model(inputs=f"Evaluate the performance of the following code.{history_source_code}")
            # feedback=f"{str(review)}Below are the Linux runtime performance metrics of the kernel: l1_dcache_hit_rate:{l1_dcache_hit_rate_kernel}, llc_hit_rate:{llc_hit_rate_kernel}, cache_miss_rate:{cache_miss_rate_kernel}.And There are torch example performance metrics:l1_dcache_hit_rate:{l1_dcache_hit_rate_torch}, llc_hit_rate:{llc_hit_rate_torch}, cache_miss_rate:{cache_miss_rate_torch} .Please optimize the code based on the above metrics and their corresponding values to achieve better performance during the code's execution."
            result=self.performance_refine(text=text,history_source_code=history_source_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,
                                           l1_dcache_hit_rate_kernel=l1_dcache_hit_rate_kernel,llc_hit_rate_kernel=llc_hit_rate_kernel,cache_miss_rate_kernel=cache_miss_rate_kernel,
                                           l1_dcache_hit_rate_torch=l1_dcache_hit_rate_torch,llc_hit_rate_torch=llc_hit_rate_torch,cache_miss_rate_torch=cache_miss_rate_torch,review=review)
        return result
    
    def refine_new(self,history):
        history_res=history[-1]
        history_source_code="source_code:"+str(history_res["init_code"]["source_code"])
        history_extension_code="extension_code:"+str(history_res["init_code"]["extension_code"])
        history_setup_code="setup_code:"+str(history_res["init_code"]["setup_code"])
        query=history_res["init_code"]["query"]
        if history_res["eval_result"]["flag_compile"]==False:
            feedback="but exist compile bug:"+str(history_res["eval_result"]["feedback"])
            result=self.compile_refine(text=query,history_source_code=history_source_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,feedback=feedback)
        elif history_res["eval_result"]["flag_correctness"]==False:
            review=self.review_model(inputs=f"Evaluate the correctness of the following code:{history_source_code}\n")
            result=self.correctness_refine(text=query,history_source_code=history_source_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,review=review)
        else:
            l1_dcache_hit_rate_kernel=history_res["eval_result"]["kernel"]["l1_dcache_hit_rate"]
            llc_hit_rate_kernel=history_res["eval_result"]["kernel"]["llc_hit_rate"]
            cache_miss_rate_kernel=history_res["eval_result"]["kernel"]["cache_miss_rate"]
            l1_dcache_hit_rate_torch=history_res["eval_result"]["torch"]["l1_dcache_hit_rate"]
            llc_hit_rate_torch=history_res["eval_result"]["torch"]["llc_hit_rate"]
            cache_miss_rate_torch=history_res["eval_result"]["torch"]["cache_miss_rate"]
            review=self.review_model(inputs=f"Evaluate the performance of the following code:{history_source_code}")
            result=self.performance_refine(text=query,history_source_code=history_source_code,history_extension_code=history_extension_code,history_setup_code=history_setup_code,
                                           l1_dcache_hit_rate_kernel=l1_dcache_hit_rate_kernel,l1_dcache_hit_rate_torch=l1_dcache_hit_rate_torch,
                                           llc_hit_rate_kernel=llc_hit_rate_kernel,llc_hit_rate_torch=llc_hit_rate_torch,
                                           cache_miss_rate_kernel=cache_miss_rate_kernel,cache_miss_rate_torch=cache_miss_rate_torch,review=review)
        return result
    
class ReviewGenerator:
    def __init__(self):
        self.review_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )

        self.language="en"
        self.prompt_manager=PromptManager(language=self.language)
        self.review_correctness_prompt=self.prompt_manager.get_review_prompt_correctness()
        self.review_performance_prompt=self.prompt_manager.get_review_prompt_performance()

    def review_correctness(self,information,source_code):
        prompt_template=self.review_correctness_prompt
        prompt=prompt_template.format(
            source_code=source_code,
            information=information
        )
        result=self.review_model.invoke(prompt)
        return {
            "review":result
        }

    def review_performance(self,information,source_code):
        prompt_template=self.review_performance_prompt
        prompt=prompt_template.format(
            source_code=source_code,
            information=information
        )
        result=self.review_model.invoke(prompt)
        return {
            "review":result
        }

async def _generate_review_correctness(source_code,information):
    review_generator=ReviewGenerator()
    result=review_generator.review_correctness(source_code=source_code,information=information)
    return result

async def _generate_review_performance(source_code,information):
    review_generator=ReviewGenerator()
    result=review_generator.review_performance(source_code=source_code,information=information)
    return result

async def _compile_refine(text,extension_name,method_name,setup_name,kernel_name,package_name,information,eval_result):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information=information)
    result=refine_generator.compile_refine(text=text,history_source_code=eval_result.get("source_code"),history_extension_code=eval_result.get("extension_code"),
                                           history_setup_code=eval_result.get("setup_code"),feedback=eval_result.get("feedback"))
    return result

async def _compile_refine_general(text,extension_name,method_name,setup_name,kernel_name,package_name,source_code,extension_code,setup_code,feedback,description,input,output):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information="")
    result=refine_generator.compile_refine_general(text=text,history_source_code=source_code,history_extension_code=extension_code,
                                           history_setup_code=setup_code,feedback=feedback,description=description,input=input,output=output)
    return result

async def _correctness_refine(text,extension_name,method_name,setup_name,kernel_name,package_name,information,review,eval_result):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information=information)
    result=refine_generator.correctness_refine(text=text,history_source_code=eval_result.get("source_code"),history_extension_code=eval_result.get("extension_code"),
                                               history_setup_code=eval_result.get("setup_code"),review=review)
    return result

async def _correctness_refine_general(text,extension_name,method_name,setup_name,kernel_name,package_name,review,source_code,extension_code,setup_code,ut_code,kernel_ref_code,description,input,output):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information="")
    result=refine_generator.correctness_refine_general(text=text,history_source_code=source_code,history_extension_code=extension_code,
                                               history_setup_code=setup_code,review=review,ut_code=ut_code,kernel_ref_code=kernel_ref_code,description=description,input=input,output=output)
    return result

async def _performance_refine(text,extension_name,method_name,setup_name,kernel_name,package_name,information,review,eval_result):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information=information)
    result=refine_generator.performance_refine(text=text,history_source_code=eval_result.get("history_source_code"),history_extension_code=eval_result.get("history_extension_code"),history_setup_code=eval_result.get("history_setup_code"),
                                               l1_dcache_hit_rate_kernel=eval_result.get("l1_dcache_hit_rate_kernel"),l1_dcache_hit_rate_torch=eval_result.get("l1_dcache_hit_rate_torch"),
                                               llc_hit_rate_kernel=eval_result.get("llc_hit_rate_kernel"),llc_hit_rate_torch=eval_result.get("llc_hit_rate_torch"),
                                               cache_miss_rate_kernel=eval_result.get("cache_miss_rate_kernel"),cache_miss_rate_torch=eval_result.get("cache_miss_rate_torch"),review=review)
    return result

async def _refine_simple(text,extension_name,method_name,setup_name,kernel_name,package_name,eval_result,description,input,output):
    refine_generator=RefineCodeGenerator(extension_name=extension_name,method_name=method_name,setup_name=setup_name,kernel_name=kernel_name,package_name=package_name,information="")
    result=refine_generator.refine_simple(text=text,history_source_code=eval_result.get("source_code"),history_extension_code=eval_result.get("extension_code"),
                                               history_setup_code=eval_result.get("setup_code"),description=description,input=input,output=output)
    return result

async def _refine_ut_general(ut_code,review,method_name,source_code,extension_code,setup_code,package_name,kernel_ref_code,description,input,output,language="en"):
    prompt_manager=PromptManager(language=language)
    refine_ut_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    refine_ut_prompt=prompt_manager.get_refine_ut_prompt()
    prompt=refine_ut_prompt.format(
        ut_code=ut_code,
        review=review,
        method_name=method_name,
        package_name=package_name,
        source_code=source_code,
        extension_code=extension_code,
        setup_code=setup_code,
        kernel_ref_code=kernel_ref_code,
        description=description,
        input=input,
        output=output
    )
    result=refine_ut_model.invoke(prompt)
    import re
    result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result_1

