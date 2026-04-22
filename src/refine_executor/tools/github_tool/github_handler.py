import os
from pathlib import Path
from .file_processor import get_code_files_in_dir, git_process_url

# 假设 convert 模块已存在
from .url_extractor import extract_urls
from .github_handler_tool import parse_github_url,temporary_github_repo,temporary_github_repo_folder,temporary_github_file

def process_query(query: str) -> tuple:
    """Process a GitHub URL and return (code_dict, text_dict)"""
    all_code, all_text = {}, {}
    urls=extract_urls(query)
    for url in urls:
        type_content = parse_github_url(url)
        if type_content == "repo":
            with temporary_github_repo(url) as repo_dir:
                text_files, code_files = get_code_files_in_dir(repo_dir)
                code_content, text_content = git_process_url(code_files, text_files)
                _merge_dicts(all_code, code_content)
                _merge_dicts(all_text, text_content)
                
        elif type_content == "folder":
            with temporary_github_repo_folder(url) as folder_dir:
                text_files, code_files = get_code_files_in_dir(folder_dir)
                code_content, text_content = git_process_url(code_files, text_files)
                _merge_dicts(all_code, code_content)
                _merge_dicts(all_text, text_content)
                
        elif type_content == "file":
            with temporary_github_file(url) as file_path:
                from .file_processor import is_file_code_file, git_process_file
                file_abs, is_code = is_file_code_file(file_path)
                if file_abs:
                    content_dict = git_process_file(file_abs, is_code)
                    target = all_code if is_code else all_text
                    _merge_dicts(target, content_dict)
    
    return all_code, all_text

def _merge_dicts(target: dict, source: dict):
    """Merge source into target with duplicate key handling"""
    for key, value in source.items():
        new_key = key
        i = 1
        while new_key in target:
            new_key = f"{key}_{i}"
            i += 1
        target[new_key] = value