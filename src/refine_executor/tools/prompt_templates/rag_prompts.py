from typing import List
from langchain_core.documents import Document

def generate_rag_code_file_template_kernel():
    prompt_dict={
        "cn":"""该代码的文件名为 {file_name}，是否属于核函数：{is_kernel}，代码开发语言为 {language}，所属类别为 {family}，符合的标准为 {standard}，适配的框架为 {framework}""",
        "en":"""The storage file name of this code is {file_name}, whether it is a kernel function: {is_kernel}, the code development language is {language}, its family category is {family}, it complies with the standard of {standard}, and is compatible with the framework of {framework}."""
    }
    return prompt_dict

def generate_rag_code_file_template():
    prompt_dict={
        "cn":"""该代码的文件名为{file_name},是否属于核函数:{is_kernel},代码开发语言为{language}""",
        "en":"""The storage file name of this code is {file_name}, whether it is a kernel function: {is_kernel}, the code development language is {language}."""      
    }
    return prompt_dict

def generate_rag_code_url_template_kernel():
    prompt_dict={
        "cn":"""该代码的标题为 {title}，是否属于核函数：{is_kernel}，代码开发语言为 {language}，所属类别为 {family}，符合的标准为 {standard}，适配的框架为 {framework}""",
        "en":"""The title of this code is {title}, whether it is a kernel function: {is_kernel}, the code development language is {language}, its family category is {family}, it complies with the standard of {standard}, and is compatible with the framework of {framework}."""
    }
    return prompt_dict

def generate_rag_code_url_template():
    prompt_dict={
        "cn":"""该代码的标题为{title},是否属于核函数:{is_kernel},代码开发语言为{language}""",
        "en":"""The title of this code is {title}, whether it is a kernel function: {is_kernel}, the code development language is {language}."""      
    }
    return prompt_dict

def prompt_rag_code(docs:List[Document],language)->str:
    prompt_code_file_template_kernel=generate_rag_code_file_template_kernel()[language]
    prompt_code_file_template=generate_rag_code_file_template()[language]
    prompt_code_url_template_kernel=generate_rag_code_url_template_kernel()[language]
    prompt_code_url_template=generate_rag_code_url_template()[language]
    result=""
    for doc in docs:
        if "is_kernel" not in doc.metadata.keys():
            continue
        if (doc.metadata['is_kernel']) and ("url" not in doc.metadata.keys()):
            meta_prompt=prompt_code_file_template_kernel.format(
                file_name=doc.metadata['file_name'],
                is_kernel=doc.metadata['is_kernel'],
                language=doc.metadata['language'],
                family=doc.metadata['family'],
                standard=doc.metadata['standard'],
                framework=doc.metadata['framework'],
            )
        if (not doc.metadata["is_kernel"]) and ("url" not in doc.metadata.keys()):
            meta_prompt=prompt_code_file_template.format(
                file_name=doc.metadata['file_name'],
                is_kernel=doc.metadata['is_kernel'],
                language=doc.metadata['language'],
            )
        if (doc.metadata["is_kernel"]) and ("url" in doc.metadata.keys()):
            meta_prompt=prompt_code_url_template_kernel.format(
                title=doc.metadata["title"] if "title" in doc.metadata.keys() else "",
                is_kernel=doc.metadata["is_kernel"],
                language=doc.metadata["language"],
                family=doc.metadata["family"],
                standard=doc.metadata["standard"],
                framework=doc.metadata["framework"],
            )
        if (not doc.metadata["is_kernel"]) and ("url" in doc.metadata.keys()):
            meta_prompt=prompt_code_url_template.format(
                title=doc.metadata["title"] if "title" in doc.metadata.keys() else "",
                is_kernel=doc.metadata["is_kernel"],
                language=doc.metadata["language"]
            )
        result+=meta_prompt+"\n"+doc.page_content+"\n\n"
    return result