from configs import RemoteGemmExecutor,gen_config
from other_api import backup_proxy_in_process,clear_proxy_in_process,restore_proxy_in_process
from data_utils import extract_code_blocks,parse_perf_output
from rag_modules import enhance_query_with_hyde
from url_processor import process_query,get_ref_code_rel,get_ref_text_rel
from LLM import get_code_embedding_model,get_text_embedding_model
from pipeline import predict_api_with_RAG,predict_api_with_RAG_old
from memory_bank import UserMemoryManager,LocalMemoryRetrieval,UserMemoryManager_new
from evaluator import general_evaluator_performance,general_evaluator_correctness,GeneralEvaluator
from pydantic import BaseModel,Field
from typing import List,Dict
from pipeline import InitCodeGenerator
from rag_data import RAGManager


async def _memory_manager(memory_args):
    memory_manager=UserMemoryManager(memory_basic_dir=memory_args.get("memory_basic_dir"),memory_file=memory_args.get("memory_file"))
    return memory_manager

async def _get_memory(user_name:str,memory_manager,memory_args,rag_args)->Dict:
    text_embedding=get_text_embedding_model(rag_args.get("text_model"))
    code_embedding=get_code_embedding_model(rag_args.get("code_model"))
    local_memory_qa=LocalMemoryRetrieval()
    local_memory_qa.init_cfg(
        text_embedding_model=text_embedding,
        code_embedding_model=code_embedding,
        top_k=memory_args.get("memory_search_top_k"),
        language=memory_args.get("language")
    )
    hello_msg,user_memory,user_name,user_memory_code_index,user_memory_text_index=memory_manager.enter_user(name=user_name,local_memory_qa=local_memory_qa)
    hello_msg+="\n"+"Welcome to use ai coding assitance,please enter your question to start conversation"
    return {
        "user_memory":user_memory,
        "user_memory_code_index":user_memory_code_index,
        "user_memory_text_index":user_memory_text_index,
        "local_memory_qa":local_memory_qa
    }

async def _create_session(memory_args,rag_args,user_id)->str:
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    session_id=memory_manager.create_new_session(user_id=user_id)
    return session_id

async def _validate_session(user_id:str,session_id:str,memory_args,rag_args):
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    flag,info=memory_manager.validate_session(user_id=user_id,session_id=session_id)
    return flag,info

async def _add_dialogue(memory_args,rag_args,session_id,role,content):
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    memory_manager.add_dialogue_to_session(session_id=session_id,role=role,content=content)

async def _get_session_context(memory_args,rag_args,session_id):
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    context=memory_manager.get_session_full_context(session_id=session_id)
    return context

async def _persist_session(memory_args,rag_args,user_id,session_id):
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    memory_manager.persist_session_to_chroma(user_id=user_id,session_id=session_id)

async def _retrieve_similar_sessions(memory_args,rag_args,user_id,query):
    memory_manager=UserMemoryManager_new(memory_args=memory_args,rag_args=rag_args)
    results=memory_manager.retrieve_similar_sessions(user_id=user_id,query=query)
    return results


async def _rewrite_prompt(original_prompt:str,data_prompt:str,remote_args,rag_args)->Dict:
    text_embedding=get_text_embedding_model(rag_args.get("text_model"))
    code_embedding=get_code_embedding_model(rag_args.get("code_model"))
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    with RemoteGemmExecutor(
        host=remote_args.get("HOST"),
        user_name=remote_args.get("USER"),
        password=remote_args.get("PASSWORD"),
        remote_project_dir=remote_args.get("remote_project_dir"),
        remote_py_dir=remote_args.get("remote_py_dir")
    ) as executor:
        try:
            cpu_info=executor.get_cpu_info()
            cpu_info_str=""
            for id,info in cpu_info.items():
                cpu_info_str+=f"{id}:{info};"
            gcc_info=executor.get_gcc_info()
            gcc_info_str=""
            for id,info in gcc_info.items():
                gcc_info_str+=f"{id}:{info};"
            # test_query=executor.load_remote_test_cpp()
            # cmake_query=executor.load_remote_CMakeList()
        except Exception as e:
            raise RuntimeError
        proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
        proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
        similarity_query=enhance_query_with_hyde(question=original_prompt)
        proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
        code_blocks=extract_code_blocks(similarity_query)
        code_content=""
        for u in code_blocks:
            code_content+=str(u)
            code_content+="\n"
        query=original_prompt+f"\nCPU information:{cpu_info_str}"
        query=query+f"\nGCC information:{gcc_info_str}"
        query=query+"\nConsidering the above CPU information and GCC information, generate code that is compatible with or tailored to the aforementioned hardware and compiler, ensuring that the kernel code, extension code, and setup code can compile and run successfully."
        information=f"\nCPU information:{cpu_info_str},\nGCC information:{gcc_info_str},\nConsidering the above CPU information and GCC information, generate code that is compatible with or tailored to the aforementioned hardware and compiler, ensuring that the kernel code, extension code, and setup code can compile and run successfully."
        query=query+data_prompt
        temp_code_dict,temp_text_dict=process_query(query=query)
        code_rel=get_ref_code_rel(query=query,code_dict=temp_code_dict,code_embeddings=code_embedding)
        text_rel=get_ref_text_rel(query=query,text_dict=temp_text_dict,text_embeddings=text_embedding)
        
        return {
            "query":query,
            "code":code_content,
            "information":information
        }

async def _enhance_prompt(prompt:str):
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    similarity_query=enhance_query_with_hyde(question=prompt)
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    code_blocks=extract_code_blocks(similarity_query)
    code_content=""
    for u in code_blocks:
        code_content+=str(u)
        code_content+="\n"
    return {
        "text_content":similarity_query,
        "code_content":code_content
    }
    
async def _get_urls_rel_content(text_content:str,code_content:str,rag_args:any):
    text_embedding=get_text_embedding_model(rag_args.get("text_model"))
    code_embedding=get_code_embedding_model(rag_args.get("code_model"))

    temp_code_dict,temp_text_dict=process_query(query=text_content)
    code_rel=get_ref_code_rel(query=code_content,code_dict=temp_code_dict,code_embeddings=code_embedding)
    text_rel=get_ref_text_rel(query=text_content,text_dict=temp_text_dict,text_embeddings=text_embedding)
    return {
        "code_rel":code_rel,
        "text_rel":text_rel
    }

async def _rewrite_prompt_simple(prompt:str,rag_args)->Dict:
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    text_embedding=get_text_embedding_model(rag_args.get("text_model"))
    code_embedding=get_code_embedding_model(rag_args.get("code_model"))
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    similarity_query=enhance_query_with_hyde(question=prompt)
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    code_blocks=extract_code_blocks(similarity_query)
    code_content=""
    for u in code_blocks:
        code_content+=str(u)
        code_content+="\n"
    temp_code_dict,temp_text_dict=process_query(query=prompt)
    code_rel=get_ref_code_rel(query=prompt,code_dict=temp_code_dict,code_embeddings=code_embedding)
    text_rel=get_ref_text_rel(query=prompt,text_dict=temp_text_dict,text_embeddings=text_embedding)
    return {
        "code_rel":code_rel,
        "text_rel":text_rel
    }

async def _get_information(remote_args):
    with RemoteGemmExecutor(
        host=remote_args.get("HOST"),
        user_name=remote_args.get("USER"),
        password=remote_args.get("PASSWORD"),
        remote_project_dir=remote_args.get("remote_project_dir"),
        remote_py_dir=remote_args.get("remote_py_dir")
    ) as executor:
        try:
            cpu_info=executor.get_cpu_info()
            cpu_info_str=""
            for id,info in cpu_info.items():
                cpu_info_str+=f"{id}:{info};"
            gcc_info=executor.get_gcc_info()
            gcc_info_str=""
            for id,info in gcc_info.items():
                gcc_info_str+=f"{id}:{info};"
        except Exception as e:
            raise RuntimeError
    return {
        "cpu_info":cpu_info_str,
        "gcc_info":gcc_info_str
    }

         

async def _generate_init_code(query,rag_args,memory_args,user_name,memory_dict,code_embedding_model,text_embedding_model,extension_name,method_name,package_name,kernel_name,setup_name):
    init_generator=InitCodeGenerator(rag_args=rag_args,memory_args=memory_args,user_memory=memory_dict.get("user_memory"),user_name=user_name,user_memory_text_index=memory_dict.get("user_memory_text_index"),user_memory_code_index=memory_dict.get("user_memory_code_index"),
                                     code_embedding_model=code_embedding_model,text_embedding_model=text_embedding_model,local_memory_qa=memory_dict.get("local_memory_qa"),extension_name=extension_name,method_name=method_name,package_name=package_name,kernel_name=kernel_name,setup_name=setup_name)
    result=init_generator.generate_code(text=query)    
    return result

async def _test(code_dict,kernel_name,extension_name,setup_name,remote_folder,remote_args,log_name,test_file,torch_name,torch_test_file):
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    import pdb;pdb.set_trace()
    feedback,flag_compile,flag_correct=general_evaluator_correctness(
        source_code=code_dict.get("source_code"),
        extension_code=code_dict.get("extension_code"),
        setup_code=code_dict.get("setup_code"),
        remote_args=remote_args,
        kernel_name=kernel_name,
        extension_name=extension_name,
        setup_name=setup_name,
        remote_folder=remote_folder
    )
    if flag_compile and flag_correct:
        eval_result={
            "flag_compile":True,
            "flag_correct":True,
        }
        log_path=general_evaluator_performance(remote_args=remote_args,remote_folder=remote_folder,log_name=log_name,test_file=test_file)
        log_torch_path=general_evaluator_performance(remote_args=remote_args,remote_folder=remote_folder,log_name=torch_name,test_file=torch_test_file)
        proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
        metrics=parse_perf_output(log_path)
        torch_metrics=parse_perf_output(log_torch_path)
        eval_result["kernel"]=metrics
        eval_result["torch"]=torch_metrics
        if eval_result["kernel"]["l1_dcache_hit_rate"]>eval_result["torch"]["l1_dcache_hit_rate"] and eval_result["kernel"]["llc_hit_rate"]>eval_result["torch"]["llc_hit_rate"] and eval_result["kernel"]["cache_miss_rate"]<eval_result["torch"]["cache_miss_rate"]:
            eval_result["flag_performance"]=True
        else:
            eval_result["flag_performance"]=False
        return eval_result
    elif flag_compile:
        return {
            "flag_compile":True,
            "flag_correct":False
        }
    else:
        return {
            "flag_compile":False,
            "flag_correct":False,
            "feedback":feedback
        }
    

async def _refine():
    pass

async def _test_correctness(code_dict:Dict,kernel_name,extension_name,setup_name,remote_folder,remote_args)->Dict:
    # shape_data=["M, N, K = 1024, 1024, 1024",
    # "A = torch.randn(M, K, dtype=torch.float32)",
    # "B = torch.randn(K, N, dtype=torch.float32)"]
    # backup_path=insert_lines(code_list=shape_data,line_num=8,remote_args=remote_args)
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    feedback,flag_compile,flag_correct=general_evaluator_correctness(
        source_code=code_dict.get("source_code"),
        extension_code=code_dict.get("extension_code"),
        setup_code=code_dict.get("setup_code"),
        remote_args=remote_args,
        kernel_name=kernel_name,
        extension_name=extension_name,
        setup_name=setup_name,
        remote_folder=remote_folder
    )
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    # restore_file(backup_path=backup_path)
    # 需要处理的time,diff,Cache等内容
    if flag_compile and flag_correct:
        return {
            "flag_compile":True,
            "flag_correct":True
        }
    elif flag_compile:
        return {
            "flag_compile":True,
            "flag_correct":False
        }   
    else:
        return {
            "flag_compile":False,
            "flag_correct":False,
            "feedback":feedback
        }

async def _test_performance(remote_folder,log_name,test_file,remote_args)->Dict:
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    local_path=general_evaluator_performance(remote_args=remote_args,remote_folder=remote_folder,log_name=log_name,test_file=test_file)
    metrics=parse_perf_output(local_path)
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    return metrics

async def _test_performance_new(remote_folder,log_name,test_file,torch_name,torch_test_file,eval_result,remote_args)->Dict:
    proxy_backup={
        "http_proxy":"http://proxy-dmz.intel.com:912",
        "https_proxy":"http://proxy-dmz.intel.com:912"
    }
    proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
    proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
    log_path=general_evaluator_performance(remote_args=remote_args,remote_folder=remote_folder,log_name=log_name,test_file=test_file)
    log_torch_path=general_evaluator_performance(remote_args=remote_args,remote_folder=remote_folder,log_name=torch_name,test_file=torch_test_file)
    proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
    metrics=parse_perf_output(log_path)
    torch_metrics=parse_perf_output(log_torch_path)
    eval_result["kernel"]=metrics
    eval_result["torch"]=torch_metrics
    if eval_result["kernel"]["l1_dcache_hit_rate"]>eval_result["torch"]["l1_dcache_hit_rate"] and eval_result["kernel"]["llc_hit_rate"]>eval_result["torch"]["llc_hit_rate"] and eval_result["kernel"]["cache_miss_rate"]<eval_result["torch"]["cache_miss_rate"]:
        eval_result["flag_performance"]=True
    else:
        eval_result["flag_performance"]=False
    return eval_result

async def _update_rag(folder_path,urls,code_embedding,text_embedding,rag_args):
    try:
        rag_manager=RAGManager(text_embedding_model=text_embedding,code_embedding_model=code_embedding,
                            database_file_text_path=rag_args.get("database_file_text_path"),database_file_code_path=rag_args.get("database_file_code_path"))
        rag_manager.update(folder_path=folder_path,urls=urls)
        return {
            "flag":"Success",
            "database_file_code_path":rag_args.database_file_code_path,
            "database_file_text_path":rag_args.database_file_text_path
        }
    except Exception as e:
        return {
            "flag":"Fail",
            "reason":str(e)
        }

async def _delete_rag(folder_path,urls,code_embedding,text_embedding,rag_args):
    try:
        rag_manager=RAGManager(text_embedding_model=text_embedding,code_embedding_model=code_embedding,
                               database_file_text_path=rag_args.get("database_file_text_path"),database_file_code_path=rag_args.get("database_file_code_path"))
        rag_manager.delete_rag(folder_path=folder_path,urls=urls)
        return {
            "flag":"Success",
            "database_file_code_path":rag_args.database_file_code_path,
            "database_file_text_path":rag_args.database_file_text_path
        }
    except Exception as e:
        return {
            "flag":"Fail",
            "reason":str(e)
        }
    
async def _test_rag(question,rag_args,text_embedding,code_embedding):
    try:
        rag_manager=RAGManager(text_embedding_model=text_embedding,code_embedding_model=code_embedding,
                               database_file_text_path=rag_args.get("database_file_text_path"),database_file_code_path=rag_args.get("database_file_code_path"))
        result=rag_manager.search_rag(question)
        return result
    except Exception as e:
        return {
            "flag":"Fail",
            "reason":str(e)
        }
    
async def _retrieval_rag_text(text,rag_args,text_embedding,code_embedding):
    try:
        rag_manager=RAGManager(text_embedding_model=text_embedding,code_embedding_model=code_embedding,
                               database_file_text_path=rag_args.get("database_file_text_path"),database_file_code_path=rag_args.get("database_file_code_path"))
        result=rag_manager.search_rag_text(text)
        return result
    except Exception as e:
        return {
            "flag":"Fail",
            "reason":str(e)
        }
    
async def _retrieval_rag_code(code,rag_args,text_embedding,code_embedding):
    try:
        rag_manager=RAGManager(text_embedding_model=text_embedding,code_embedding_model=code_embedding,
                               database_file_text_path=rag_args.get("database_file_text_path"),database_file_code_path=rag_args.get("database_file_code_path"))

        result=rag_manager.search_rag_code(code=code)
        return result
    except Exception as e:
        return {
            "flag":"Fail",
            "reason":str(e)
        }
    