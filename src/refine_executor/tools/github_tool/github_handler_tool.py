import git
import tempfile
from contextlib import contextmanager
from pathlib import Path
import re
import subprocess
from typing import Optional,Iterator,List

def _run_git(cmd:list,cwd:Path)->None:
    try:
        subprocess.run(
            cmd,
            cwd=cwd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Git command failed:{' '.join(cmd)}") from e

@contextmanager
def temporary_github_repo(url: str):
    temp_dir=Path(tempfile.mkdtemp())
    try:
        print(f"克隆仓库：{url} 到 {temp_dir}")
        git.Repo.clone_from(url,temp_dir,depth=1)
        yield temp_dir
    finally:
        if temp_dir and temp_dir.exists():
            import shutil
            shutil.rmtree(temp_dir)
            print(f"已清理临时目录：{temp_dir}")

@contextmanager
def temporary_github_file(url:str,token:Optional[str]=None)->Iterator[Path]:
    cleaned_url=url.strip().rstrip("/")
    pattern=re.compile(r"github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)")
    match=pattern.search(cleaned_url)
    if not match:
        raise ValueError(
            "无效Github文件url!\n",
            "正确格式示例：https://github.com/owner/repo/blob/main/path/to/file.h"
        )
    owner,repo,ref,file_path=match.groups()
    file_name=Path(file_path).name
    temp_dir=Path(tempfile.mkdtemp())
    import shutil
    try:
        repo_dir=temp_dir/"repo"
        repo_dir.mkdir()
        if token:
            repo_url=f"https://{token}@github.com/{owner}/{repo}.git"
        else:
            repo_url=f"https://github.com/{owner}/{repo}.git"
        _run_git(["git","init","-q"],cwd=repo_dir)
        _run_git(["git","remote","add","origin",repo_url],cwd=repo_dir)
        _run_git(["git","config","core.sparseCheckout","true"],cwd=repo_dir)
        sparse_file=repo_dir/".git"/"info"/"sparse-checkout"
        sparse_file.parent.mkdir(parents=True,exist_ok=True)
        with open(sparse_file,"w") as f:
            f.write(f"/{file_path}\n")
        _run_git(["git","fetch","--depth=1","origin",ref],cwd=repo_dir)
        _run_git(["git","checkout","-q","FETCH_HEAD"],cwd=repo_dir)
        target_file=repo_dir/file_path
        if not target_file.exists():
            raise FileNotFoundError(f"文件未找到:{file_path} in {owner}/{repo}@{ref}")
        temp_file_path=temp_dir/file_name
        shutil.copy2(target_file,temp_file_path)
        print(f"从 GitHub 拉取文件：{url} → {temp_file_path}")
        yield temp_file_path
    finally:
        if temp_dir and temp_dir.exists():  
            shutil.rmtree(temp_dir,ignore_errors=True)
            print(f"已清理临时目录：{temp_dir}")

@contextmanager
def temporary_github_repo_folder(url:str,token:Optional[str]=None)->Iterator[Path]:
    import shutil
    temp_dir=Path(tempfile.mkdtemp())
    try:
        cleaned=url.strip().rstrip()
        pattern=re.compile(r"github\.com/([^/]+)/([^/]+)/tree/([^/]+)/(.+)")
        match=pattern.search(cleaned)
        if not match:
            raise ValueError(
                "无效的 GitHub 目录 URL！\n"
                "正确格式：https://github.com/owner/repo/tree/main/path/to/dir"
            )
        owner,repo,ref,dir_path=match.groups()
        dir_path=dir_path.rstrip("/")
        if token:
            repo_url=f"https://{token}@github.com/{owner}/{repo}.git"
        else:
            repo_url=f"https://github.com/{owner}/{repo}.git"
        repo_dir=temp_dir/"repo"
        repo_dir.mkdir()
        _run_git(["git","init","-q"],cwd=repo_dir)
        _run_git(["git","remote","add","origin",repo_url],cwd=repo_dir)
        _run_git(["git","config","core.sparseCheckout","true"],cwd=repo_dir)
        sparse_conf=repo_dir/".git"/"info"/"sparse-checkout"
        sparse_conf.parent.mkdir(parents=True,exist_ok=True)
        with open(sparse_conf,"w") as f:
            f.write(f"/{dir_path}/\n")
        _run_git(["git","fetch","--depth=1","origin",ref],cwd=repo_dir)
        _run_git(["git","checkout","-q","FETCH_HEAD"],cwd=repo_dir)
        target_dir=repo_dir/dir_path
        if not target_dir.exists() or not target_dir.is_dir():
            raise FileNotFoundError(f"目录不存在:{dir_path}")
        
        output_dir=repo_dir/Path(dir_path).name
        shutil.copytree(target_dir,output_dir,symlinks=False)
        print(f"已拉取 GitHub 目录：{url} → {output_dir}")
        yield output_dir
    finally:
        if temp_dir and temp_dir.exists():
            shutil.rmtree(temp_dir,ignore_errors=True)
            print(f"已清理临时目录：{temp_dir}")


# ... similar for file/folder ...

def get_code_files_from_dir(directory: Path, file_extensions: List[str] = None, max_file_size: int = 1024*1024):
    # ... walk directory, filter by extension/size ...
    code_files=[]
    text_files=[]
    for file_path in directory.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.stat().st_size>max_file_size:
            print(f"跳过超大文件：{file_path}（{file_path.stat().st_size / 1024:.2f}KB）")
            continue
        if any(part.startswith(".") for part in file_path.parts):
            continue
        exclude_dirs=["__pycache__","nodel_modules","target","build",".git","venv",".venv"]
        if any(part in exclude_dirs for part in file_path.parts):
            continue
        if file_extensions and file_path.suffix not in file_extensions:
            text_files.append(file_path)
            continue
        code_files.append(file_path)

    print(f"共收集到 {len(text_files)} 个文本文件")
    print(f"共收集到 {len(code_files)} 个代码文件")
    return code_files,text_files

#之后进行处理

def parse_github_url(url:str)->bool:
    cleaned_url=url.strip().replace(".git","").rstrip("/")
    repo_pattern = re.compile(r"github\.com/([^/]+)/([^/]+)$")
    path_pattern=re.compile(r"github\.com/([^/]+)/([^/]+)/(tree|blob)/([^/]+)/(.*)")

    repo_match=repo_pattern.search(cleaned_url)
    if repo_match:
        return "repo"
    path_match=path_pattern.search(cleaned_url)
    if path_match:
        owner,repo,type_tag,branch,path=path_match.groups()
        url_type="folder" if type_tag=="tree" else "file"
        return url_type

    return "invalid"

def parse_gemm_test_output(text):
    result={
        "correctness_tests":[],
        "performance_tests":[]
    }
    correctness_pattern=re.compile(
        r'=== Correctness Test: M=(\d+), N=(\d+), K=(\d+), alpha=[\d\.]+, beta=[\d\.]+\s===\n.*?Correctness Result: (\w+)\n',
        re.DOTALL
    )
    correctness_matches=correctness_pattern.findall(text)
    for match in correctness_matches:
        m,n,k,res=match
        result["correctness_tests"].append({
            "M":int(m),
            "N":int(n),
            "K":int(k),
            "passed":res=="PASSED"
        })
    performance_pattern=re.compile(
        r'=== Performance Benchmark: M=(\d+), N=(\d+), K=(\d+)\s===\n.*?'
        r'Speedup vs Naive: ([\d\.]+)x\s*\n'  # 允许speedup后有任意空白/换行
        r'Performance Test: (\w+) \(speedup (?:<|>=) ([\d\.]+)x\)\n',  # 匹配<或>=两种情况
        re.DOTALL
    )
    performance_matches=performance_pattern.findall(text)
    for match in performance_matches:
        m,n,k,speedup,res,threshold=match
        result["performance_tests"].append({
            "M":int(m),
            "N":int(n),
            "K":int(k),
            "speedup":float(speedup),
            "threshold":float(threshold),
            "passed":res=="PASSED"
        })
    return result