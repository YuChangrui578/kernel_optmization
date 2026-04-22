import os
from pathlib import Path
from typing import List, Tuple

CODE_EXTENSIONS = {
    '.py', '.js', '.java', '.c', '.cpp', '.h', '.hpp', '.go', '.rs', '.php',
    '.html', '.css', '.json', '.yml', '.yaml', '.toml', '.ts', '.jsx', '.tsx',".cu",".cc"
}
TEXT_EXTENSIONS = {'.txt', '.md', '.rst', '.csv', '.log', '.xml'}

def get_code_files_in_dir(
    directory: str,
    file_extensions: List[str] = None,
    exclude_dirs: List[str] = None
) -> Tuple[List[str], List[str]]:
    default_extensions = list(CODE_EXTENSIONS)
    default_exclude = ['__pycache__', '.git', 'node_modules', 'build', 'dist', '.venv', 'venv']
    
    extensions = file_extensions or default_extensions
    exclude = exclude_dirs or default_exclude
    code, other = [], []
    
    for root, dirs, files in os.walk(directory):
        dirs[:] = [d for d in dirs if d not in exclude]
        for file in files:
            path = Path(root) / file
            if path.suffix.lower() in extensions:
                code.append(str(path.absolute()))
            else:
                other.append(str(path.absolute()))
    return other, code

def get_file_content(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        return f"读取文件失败: {str(e)}"

def is_file_code_file(file_name: str, file_extensions: List[str] = None) -> Tuple[str, bool]:
    extensions = file_extensions or list(CODE_EXTENSIONS)
    path = Path(file_name).absolute()
    suffix = path.suffix.lower()
    return str(path), suffix in [e.lower() for e in extensions]

def git_process_url(code_files: List[str], text_files: List[str]) -> Tuple[dict, dict]:
    code_dict, text_dict = {}, {}
    for path in code_files:
        name = os.path.basename(path)
        code_dict[name] = get_file_content(path)
    for path in text_files:
        name = os.path.basename(path)
        if Path(path).suffix.lower() in TEXT_EXTENSIONS:
            text_dict[name] = get_file_content(path)
    return code_dict, text_dict

def git_process_file(file_path: str, is_code: bool) -> dict:
    name = os.path.basename(file_path)
    content = get_file_content(file_path)
    return {name: content}