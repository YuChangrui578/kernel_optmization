
import sys
import os

root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))

if root_path not in sys.path:
    sys.path.append(root_path)

from refine_executor.utils.data_utils import extract_code_blocks
from typing import Dict,Any
from refine_executor.tools.chatopenai import LLM_Callable
from refine_executor.tools.prompt_templates import PromptManager
from refine_executor.tools.github_tool.github_handler import process_query
from refine_executor.tools.web_tool import backup_proxy_in_process,restore_proxy_in_process,clear_proxy_in_process


async def _get_special_code(code,kernel_name,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_special_code_prompt()
    prompt=prompt.format(code=code,kernel_name=kernel_name)
     
    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return {
        "code":result.strip()
    }

async def _rewrite_ut_code(ut_code,method_name,package_name,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_rewrite_ut_code_prompt()
    prompt=prompt.format(package_name=package_name,ut_code=ut_code,method_name=method_name)
    
    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return {
        "code":result_1.strip()
    }

async def _rewrite_ut_code_exist_utils(ut_code,method_name,package_name,utils_code,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_rewrite_ut_code_exist_utils_prompt()
    prompt=prompt.format(package_name=package_name,ut_code=ut_code,method_name=method_name,utils_code=utils_code)

    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result_1=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    import pdb;pdb.set_trace()
    return {
        "code":result_1.strip()
    }

async def _rewrite_ut_code_equal(ut_code,method_name,package_name,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_rewrite_ut_code_equal_prompt()
    prompt=prompt.format(package_name=package_name,ut_code=ut_code,method_name=method_name)

    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return {
        "code":result.strip()
    }

async def _write_ut_code(package_name,method_name,method_ref_code,ut_write_path,ut_ref_path,ref_method_file_path,ut_ref_code,method_ref_code_name,naive_path,inputs,outputs,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_write_ut_code_prompt()
    prompt=prompt.format(package_name=package_name,method_name=method_name,method_ref_code=method_ref_code,ut_write_path=ut_write_path,ut_ref_path=ut_ref_path,ref_method_file_path=ref_method_file_path,ut_ref_code=ut_ref_code,method_ref_code_name=method_ref_code_name,naive_path=naive_path,inputs=inputs,outputs=outputs)
    print(prompt)
    import pdb;pdb.set_trace()

    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return {
        "code":result.strip()
    }

async def _rewrite_correctness_review(review,source_code,extension_code,setup_code,input,output,description,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_rewrite_correctness_review_prompt()
    prompt=prompt.format(review=review,source_code=source_code,extension_code=extension_code,setup_code=setup_code,input=input,output=output,description=description)

    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result.strip()


async def _rewrite_ut_review(review,ut_code,description,input,output,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_rewrite_ut_review_prompt()
    prompt=prompt.format(review=review,ut_code=ut_code,description=description,input=input,output=output)

    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result.strip()

async def _get_code(url:str):
    # def process_query(query: str) -> tuple:
    #     """Process a GitHub URL and return (code_dict, text_dict)"""
        # all_code, all_text = {}, {}
        # urls=extract_urls(query)
        # for url in urls:
        #     type_content = parse_github_url(url)
        #     if type_content == "repo":
        #         with temporary_github_repo(url) as repo_dir:
        #             text_files, code_files = get_code_files_in_dir(repo_dir)
        #             code_content, text_content = git_process_url(code_files, text_files)
        #             _merge_dicts(all_code, code_content)
        #             _merge_dicts(all_text, text_content)
                    
        #     elif type_content == "folder":
        #         with temporary_github_repo_folder(url) as folder_dir:
        #             text_files, code_files = get_code_files_in_dir(folder_dir)
        #             code_content, text_content = git_process_url(code_files, text_files)
        #             _merge_dicts(all_code, code_content)
        #             _merge_dicts(all_text, text_content)
                    
        #     elif type_content == "file":
        #         with temporary_github_file(url) as file_path:
        #             from .file_processor import is_file_code_file, git_process_file
        #             file_abs, is_code = is_file_code_file(file_path)
        #             if file_abs:
        #                 content_dict = git_process_file(file_abs, is_code)
        #                 target = all_code if is_code else all_text
        #                 _merge_dicts(target, content_dict)
        
        # return all_code, all_text
    proxy_backup={
            "http_proxy":"http://proxy-dmz.intel.com:912",
            "https_proxy":"http://proxy-dmz.intel.com:912"
        }
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    code_dict,_=process_query(url)
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    return {
        "code":code_dict
    }

async def _get_input_output_cu(kernel_code,kernel_name,language:str="en"):
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_input_output_cu_prompt()
    prompt=prompt.format(kernel_code=kernel_code,kernel_name=kernel_name)
    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    result=llm_model.invoke(prompt)
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result.strip()

async def _get_kernel_description_triton(kernel_name:str,triton_code:str,language:str="en")->str:
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_kernel_description_triton_prompt()
    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    prompt=prompt.format(kernel_name=kernel_name,triton_code=triton_code)

    result=llm_model.invoke(prompt)  
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result.strip()

async def _get_kernel_description_cu(kernel_name:str,cu_code:str,language:str="en")->str:
    prompt_manager=PromptManager(language=language)
    prompt=prompt_manager.get_kernel_description_cu_prompt()
    llm_model=LLM_Callable(
            model_name="your-local-model",
            base_url="http://10.54.34.78:30001/v1",
            api_key="empty"
        )
    prompt=prompt.format(kernel_name=kernel_name,cu_code=cu_code)
    result=llm_model.invoke(prompt)   
    import re
    result=re.sub(r"<think>.*?</think>","",result,flags=re.DOTALL)
    return result.strip()