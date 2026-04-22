
from abc import ABC, abstractmethod
import os
from typing import Optional, Tuple,List,Dict
import sys
import traceback
import paramiko
import json
import time
import re

class RemoteExecutor:
    def __init__(
        self,
        host:str,
        user_name:str,
        password:Optional[str]=None,
        key_filename:Optional[str]=None,
        port:int=22,
    ):
        self.host=host
        self.user_name=user_name
        self.password=password
        self.key_filename=key_filename
        self.port=port
        self.ssh=None
        
    def connect(self):
        self.ssh=paramiko.SSHClient()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        connect_args={
            'hostname':self.host,
            'username':self.user_name,
            'port':self.port,
            'timeout':15
        }
        if self.key_filename:
            connect_args['key_filename']=os.path.expanduser(self.key_filename)
        else:
            connect_args['password']=self.password
        self.ssh.connect(**connect_args)
        print("✅ SSH 连接成功")

    def store_code(self,source_code:str,extension_code:str,setup_code:str,kernel_name:str,extension_name:str,setup_name:str,remote_folder:str):
        if not self.ssh:
            self.connect()
        try:
            remote_source_path=f"{remote_folder}/{kernel_name}"
            remote_extension_path=f"{remote_folder}/{extension_name}"
            remote_setup_path=f"{remote_folder}/{setup_name}"
            sftp=self.ssh.open_sftp()
            with sftp.open(remote_source_path,"w") as f_source:
                f_source.write(source_code.strip().encode("utf-8"))
            
            with sftp.open(remote_extension_path,"w") as f_extension:
                f_extension.write(extension_code.strip().encode("utf-8"))

            with sftp.open(remote_setup_path,"w") as f_setup:
                f_setup.write(setup_code.strip().encode("utf-8"))
            sftp.close()
            return True,""
        except Exception as e:
            traceback.print_exc()
            return False,str(e)
        
    def split_path_to_dir_and_file(self,path:str)->tuple[str,str]:
        if not path:
            return "",""
        dir_path,file_name=os.path.split(os.path.normpath(path))
        if not file_name and dir_path:
            dir_path,file_name=os.path.split(dir_path)
        return dir_path,file_name

    def test_general_code(self,remote_folder:str):
        if not self.ssh:
            self.connect()
        try:
            res,flag=self.run_on_remote_py(remote_folder=remote_folder)
            if flag:
                return res,flag
            else:
                cmd=f"cd {remote_folder} && rm -rf *.egg-info "
                self.ssh.exec_command(cmd,timeout=600)
                return res,flag
        except Exception as e:
            print(e)

    def run_on_remote_py(
        self,
        cmd
    ):
        if not self.ssh:
            self.connect()
        try:
            stdin,stdout,stderr=self.ssh.exec_command(cmd,timeout=600)
            stdout_str=stdout.read().decode("utf-8").strip()
            stderr_str=stderr.read().decode("utf-8").strip()
            def has_python_exception(text: str) -> bool:
                import re
                pattern = r'\b(?:ImportError|ModuleNotFoundError|KeyError|AttributeError|NameError|TypeError|ValueError|FileNotFoundError|OSError|RuntimeError|AssertionError|SyntaxError|IndentationError)\s*:'
                return bool(re.search(pattern, text))
            if stderr_str and has_python_exception(stderr_str):
                return stderr_str,False
            lines=stdout_str.splitlines()
            json_line=lines[-1] if lines else ""
            try:
                metrics=json.loads(json_line)
                return metrics,True
            except json.JSONDecodeError:
                return stderr_str,False
        except Exception as e:
            print(f"Error:{e}")
            return None,False

    def run_compile_on_remote(
        self,
        remote_folder
    ):
        if not self.ssh:
            self.connect()
        try:
            # 这里可能之后会修改
            build_cmd=f"""
                bash -l -c "
                export https_proxy=http://proxy.ims.intel.com:911 && 
                source /home/yuchangrui/intel/oneapi/setvars.sh && source /home/yuchangrui/.venv/bin/activate &&
                cd {remote_folder} &&
                pip install -e . --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple"
            """
            error=self.run_build_with_error_limit(build_cmd=build_cmd)
            if error:
                return error,False
            return None,True
        except Exception as e:
            traceback.print_exc()
            print(f"Error:{e}")
            return None,False
    
    def run_build_with_error_limit(
        self,
        build_cmd,
        max_error_lines:int=50,
        total_timeout:int=120,
    )->Optional[str]:
        if not self.ssh:
            self.connect()
        warning_regex=re.compile(r"warning:",re.IGNORECASE)
        chan=self.ssh.get_transport().open_session()
        chan.settimeout(total_timeout)
        chan.exec_command(build_cmd)
        error_lines=[]
        start_time=time.time()
        try:
            while True:
                if time.time()-start_time>total_timeout:
                    chan.close()
                    return " Build timed out."
                if chan.recv_stderr_ready():
                    chunk=chan.recv_stderr(4096).decode("utf-8",errors="replace")
                    print(chunk)
                    if chunk:
                        lines=chunk.splitlines(keepends=True)
                        for line in lines:
                            line_stripped=line.rstrip("\n\r")
                            if warning_regex.search(line_stripped):
                                continue
                            error_lines.append(line)
                            if len(error_lines)>=max_error_lines:
                                chan.close()
                                return "".join(error_lines[:max_error_lines])
                else:
                    time.sleep(0.1)
                if chan.exit_status_ready():
                    exit_code=chan.recv_exit_status()
                    if exit_code==0:
                        return None
                    else:
                        remaining=chan.recv_stderr(8192).decode("utf-8",errors="replace")
                        error_lines.extend(remaining.splitlines(keepends=True))
                        return "".join(error_lines[:max_error_lines])
        except Exception as e:
            return f"Error during execution:{e}"
    
    def run_warmup(self,warmup_cmd:str,iterations:int=3):
        for i in range(iterations):
            self.ssh.exec_command(warmup_cmd)
        print(f"warmup completed ({iterations}) iterations")
    
    def run_write_ut_on_remote(
        self,
        UT_code,
        UT_file_new,
    ):
        if not self.ssh:
            self.connect()
        try:
            cmd_clear=f"echo -n '' >{UT_file_new}"
            stdin,stdout,stderr=self.ssh.exec_command(cmd_clear,timeout=600)
            stderr_clear=stderr.read().decode("utf-8").strip()
            if stderr_clear:
                print(f"清空远程文件夹失败:{stderr_clear}")
                return False
            escaped_ut_code=UT_code.replace('"','\\"').replace('\n','\\n')
            cmd_write=f'echo -e "{escaped_ut_code}" > {UT_file_new}'
            stdin,stdout,stderr=self.ssh.exec_command(cmd_write,timeout=600)
            stderr_write=stderr.read().decode("utf-8").strip()
            if stderr_write:
                print(f"写入UT代码失败:{stderr_write}")
                return False
            cmd_verify=f"cat {UT_file_new} 2>/dev/null"
            stdin,stdout,stderr=self.ssh.exec_command(cmd_verify,timeout=600)
            remote_content=stdout.read().decode("utf-8")
            if len(remote_content.strip())!=len(UT_code.strip()):
                print(f"写入内容不完整：本地长度{len(UT_code)}，远程长度{len(remote_content)}")
                return False
            print(f"UT代码已成功写入远程文件:{UT_file_new}")
            return True
        except Exception as e:
            print(f"写入远程UT文件异常:{str(e)}")
            return False
        
    def run_ut_on_remote(
        self,
        ut_file_new
    ):
        
        if not self.ssh:
            self.connect()
        try:
            dir_path,file_name=self.split_path_to_dir_and_file(ut_file_new)
            #cmd=f"source /home/changrui/intel/oneapi/setvars.sh && source /home/changrui/miniconda3/bin/activate && conda activate intel-extension && cd {dir_path} && python {file_name}"
            cmd=f"""
bash -l -c "
source /home/yuchangrui/intel/oneapi/setvars.sh &&
source /home/yuchangrui/.venv/bin/activate && cd {dir_path} && python {file_name}"
"""
            stdin,stdout,stderr=self.ssh.exec_command(cmd,timeout=600)
            output = ""
            for line in iter(stdout.readline, ""):
                print(line, end="")
                output += line

            stdout_str=stdout.read().decode("utf-8").strip()
            stderr_str=stderr.read().decode("utf-8").strip()
            if stderr_str:
                print("❌ ERROR:", stderr_str)

            exit_status = stdout.channel.recv_exit_status()
            print(f"✅ 退出码: {exit_status}")
            return output,stderr_str
        except Exception as e:
            print(f"Error:{e}")
            traceback.print_exc()
            return "",""

    def perf_collect(self,log_name:str,test_file:str,events:List=None):
        events_str=','.join(events or [
            "cycles",
            "instructions",
            "cpu-cycles",
            "cache-references",
            "cache-misses",
            "L1-dcache-loads",
            "L1-dcache-load-misses",
            "L1-dcache-stores",
            "L1-dcache-store-misses",
            "LLC-loads",
            "LLC-load-misses",
            "LLC-stores",
            "LLC-store-misses",
            "dTLB-loads",
            "dTLB-load-misses",
            "branch-instructions",
            "branch-misses"
        ])
        perf_log=f"/tmp/{log_name}.log"
        test_dir,test_file_name=self.split_path_to_dir_and_file(path=test_file)
        try:
            cmd=f"""export SGLANG_USE_CPU_ENGINE=1 &&
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu &&
export LD_PRELOAD=${{LD_PRELOAD}}:/home/yuchangrui/.venv/lib/libiomp5.so:${{LD_LIBRARY_PATH}}/libtcmalloc.so.4:${{LD_LIBRARY_PATH}}/libtbbmalloc.so.2 &&
source /home/yuchangrui/intel/oneapi/setvars.sh --force && source /home/yuchangrui/.venv/bin/activate && cd {test_dir} && perf stat -o {perf_log} -e {events_str} python {test_file_name}"""
            stdin,stdout,stderr=self.ssh.exec_command(cmd)
            exis_status=stdout.channel.recv_exit_status()
            if exis_status!=0:
                raise RuntimeError(f"Test failed :{stderr.read().decode()}")
            return stdout.read().decode("utf-8")
        except Exception as e:
            traceback.print_exc()
            print(e)
        finally:
            print("Perf collection completed")
    
    

class BaseEvaluator(ABC):
    @abstractmethod
    def evaluate_compile(self) -> Tuple[int,str,str,bool,str,dict]:
        """Return True if response is acceptable."""
        pass
    @abstractmethod
    def evaluate_correctness(self):
        pass
    @abstractmethod
    def evaluate_performance(self):
        pass

class GeneralEvaluator(BaseEvaluator):
    def __init__(self,host,user_name,password):
        super().__init__()
        self.host=host
        self.user_name=user_name
        self.password=password

    def store_code(self,source_code,extension_code,setup_code,kernel_name,extension_name,setup_name,remote_folder):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            flag,info=executor.store_code(source_code=source_code,extension_code=extension_code,setup_code=setup_code,kernel_name=kernel_name,extension_name=extension_name,setup_name=setup_name,remote_folder=remote_folder)
            return flag,info
        except Exception as e:
            traceback.print_exc()
            return False,str(e)

    def evaluate_compile(
        self,
        remote_folder
    ):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            error,flag=executor.run_compile_on_remote(remote_folder=remote_folder)
            return {
                "flag":flag,
                "error":str(error)
            }
        except Exception as e:
            return {
                "flag":False,
                "error":str(e)
            }
        
    def evaluate_correctness(self,test_file):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            test_dir,test_file_name=executor.split_path_to_dir_and_file(path=test_file)
            cmd=f"""export SGLANG_USE_CPU_ENGINE=1 &&
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu &&
export LD_PRELOAD=${{LD_PRELOAD}}:/home/yuchangrui/.venv/lib/libiomp5.so:${{LD_LIBRARY_PATH}}/libtcmalloc.so.4:${{LD_LIBRARY_PATH}}/libtbbmalloc.so.2 &&
source /home/yuchangrui/intel/oneapi/setvars.sh --force && source /home/yuchangrui/.venv/bin/activate && cd {test_dir} && python {test_file_name}"""
            res,flag=executor.run_on_remote_py(cmd=cmd)
            if flag:
                if "correctness" in res.keys() and float(res["correctness"])<1e-3:
                    return {
                        "flag":True,
                        "error":""
                    }
                else:
                    res_str="correctness has bug"
                    return {
                        "flag":False,
                        "error":res_str
                    }
            else:
                return {
                        "flag":False,
                        "error":res
                    }   
        except Exception as e:
            print(f"Error:{e}")
            traceback.print_exc()


    def evaluate_performance(self,log_name,test_file):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            test_dir,test_file_name=executor.split_path_to_dir_and_file(path=test_file)
            WARMUP_CMD=f"""export SGLANG_USE_CPU_ENGINE=1 &&
export LD_LIBRARY_PATH=/usr/lib/x86_64-linux-gnu &&
export LD_PRELOAD=${{LD_PRELOAD}}:/home/yuchangrui/.venv/lib/libiomp5.so:${{LD_LIBRARY_PATH}}/libtcmalloc.so.4:${{LD_LIBRARY_PATH}}/libtbbmalloc.so.2 &&
source /home/yuchangrui/intel/oneapi/setvars.sh --force && source /home/yuchangrui/.venv/bin/activate && cd {test_dir} && python {test_file_name}"""
            executor.run_warmup(WARMUP_CMD,iterations=5)
            stdout=executor.perf_collect(log_name=log_name,test_file=test_file)
            executor.download_log(log_name=log_name,local_path=f"./{log_name}.log")
            return f"./{log_name}.log"
        except Exception as e:
            print(f"Error:{e}")
            traceback.print_exc()

    def store_ut_code(self,ut_code,remote_ut_path):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            flag=executor.run_write_ut_on_remote(UT_code=ut_code,UT_file_new=remote_ut_path)
            return flag
        except Exception as e:
            print(e)
            traceback.print_exc()
            return False

    def run_ut_code(self,ut_file_new):
        try:
            executor = RemoteExecutor(host=self.host,user_name=self.user_name,password=self.password)
            out,err=executor.run_ut_on_remote(ut_file_new=ut_file_new)
            return {
                "flag":len(err)==0,
                "error":err
            }
        except Exception as e:
            return False,str(e)