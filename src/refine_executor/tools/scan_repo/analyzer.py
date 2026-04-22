import ast
import os
from collections import defaultdict,deque
import pickle

class RecursiveCallChainAnalyzer:
    def __init__(self,repo_root,cache_dir="/home/changrui/AI_Coding/scan_repo_old/.scan_cache"):
        self.repo_root=repo_root
        self.call_graph=defaultdict(list)
        self.func_defs={}
        self.all_call_chains=[]

        self.cache_dir=cache_dir
        self.cache_path=os.path.join(cache_dir,"ast_cache.pkl")
        os.makedirs(cache_dir,exist_ok=True)

    def save_cache(self):
        data={
            "call_graph":self.call_graph,
            "func_defs":self.func_defs
        }
        with open(self.cache_path,"wb") as f:
            pickle.dump(data,f)
        print("缓存已保存")

    def load_cache(self):
        if not os.path.exists(self.cache_path):
            return False
        try:
            with open(self.cache_path, "rb") as f:
                data = pickle.load(f)
            for k, v in data.items():
                setattr(self, k, v)
            return True
        except Exception as e:
            print("load err", e)
            return False

    def analyze_repo(self,force_rescan=True):
        if not force_rescan and self.load_cache():
            return self.call_graph,self.func_defs
        """全仓库扫描，构建调用图谱"""
        for root,_,files in os.walk(self.repo_root):
            for file in files:
                if not file.endswith(".py"):
                    continue
                if any(p in root for p in ["tests","docs","build","dist","__pycache__"]):
                    continue
                file_path=os.path.join(root,file)
                self._parse_single_file(file_path)
        self.save_cache()
        print("success")
        return self.call_graph,self.func_defs

    def _parse_single_file(self,file_path):
        """解析单个Python文件，提取函数定义和调用关系"""
        try:
            with open(file_path,"r",encoding="utf-8-sig") as f:
                code=f.read()
            tree=ast.parse(code)
            self._add_parent_attr(tree)
            self._extract_func_defs(tree,file_path,code)
            self._extract_func_calls(tree,file_path,code)
        except SyntaxError as e:
            print(f"解析文件失败:{file_path}:{e}")
        except UnicodeDecodeError:
            print(f"文件编码错误{file_path}")
    
    def _add_parent_attr(self,node):
        """为AST节点添加parent属性"""
        for child in ast.iter_child_nodes(node):
            child.parent=node
            self._add_parent_attr(child)
        
    def _extract_func_defs(self,tree,file_path,code):
        """提取文件中的函数定义"""
        for node in ast.walk(tree):
            if isinstance(node,ast.FunctionDef):
                func_name=node.name
                func_code=ast.get_source_segment(code,node) if code else ""
                func_params=[arg.arg for arg in node.args.args]
                self.func_defs[func_name]=(
                    file_path,
                    func_code,
                    func_params
                )
        
    def _extract_func_calls(self,tree,file_path,code):
        """提取文件中的函数调用关系"""
        for node in ast.walk(tree):
            if isinstance(node,ast.Call):
                called_func_name=self._get_called_func_name(node.func)
                if not called_func_name:
                    continue
                caller_func_name=self._get_caller_func_name(node)
                call_code=ast.get_source_segment(code,node) if code else ""
                self.call_graph[called_func_name].append({
                    "caller":caller_func_name,
                    "file":file_path,
                    "line":node.lineno,
                    "code":call_code,
                    "args":node.args
                })
    
    def _get_called_func_name(self,func_node):
        """提取被调用函数名（处理下标/属性/变量调用）"""
        if isinstance(func_node,ast.Name):
            return func_node.id
        elif isinstance(func_node,ast.Attribute):
            return func_node.attr
        elif isinstance(func_node,ast.Subscript):
            return self._get_called_func_name(func_node.value)
        elif isinstance(func_node,ast.Call):
            return self._get_called_func_name(func_node.func)
        return None
    
    def _get_caller_func_name(self,node):
        """获取调用所在的函数/方法名"""
        current_node=node
        while current_node:
            if isinstance(current_node,ast.FunctionDef):
                return current_node.name
            current_node=getattr(current_node,"parent",None)
        return "global"
    
    def is_allowed_function(self,func_name,file_path):
        if any(x in func_name.lower() for x in ["test","unittest","pytest","demo","example"]):
            return False
        if any(x in file_path.lower() for x in ["test","tests"]):
            return False
        if "model" in file_path.lower() or "module" in file_path.lower():
            return True
        return True
    
    def trace_all_call_chains(self,target_func,max_full_chains=5):
        """递归追溯目标函数的所有调用链（支持多链路/多步数）"""
        self.all_call_chains=[]
        queue=deque()
        queue.append((target_func,[target_func],[]))
        while queue:
            if len(self.all_call_chains)>=max_full_chains:
                break
            current_func,path,param_mappings=queue.popleft()
            callers=self.call_graph.get(current_func,[])
            if not callers:
                last_file=next((c["file"] for c in self.call_graph.get(current_func,[])),"")
                if self.is_allowed_function(current_func,last_file):
                    self.all_call_chains.append({
                        "chain":path,
                        "param_mappings":param_mappings,
                        "end_type":"Model"
                    })
                continue
            for caller in callers:
                caller_fun=caller["caller"]
                caller_file=caller["file"]
                if not self.is_allowed_function(caller_fun,caller_file):
                    continue
                new_path=path+[caller_fun]
                new_param_mappings=self._extract_param_mapping(
                    current_func,caller,param_mappings
                )
                queue.append((caller_fun,new_path,new_param_mappings))
        if len(self.all_call_chains)<max_full_chains:
            return self.all_call_chains
        else:
            return self.all_call_chains[:max_full_chains]
    
    def _extract_param_mapping(self,called_func,caller_info,parent_mappings):
        """提取调用时的参数映射关系"""
        called_func_def=self.func_defs.get(called_func,("","",[]))
        callled_params=called_func_def[2]
        call_args=caller_info["args"]
        new_mappings=parent_mappings.copy()
        for idx,(called_param,call_arg) in enumerate(zip(callled_params,call_args)):
            arg_name=self._parse_arg_node(call_arg)
            if not arg_name:
                continue
            new_mappings.append({
                "level":len(parent_mappings)+1,
                "called_param":called_param,
                "call_arg":arg_name,
                "call_file":caller_info["file"],
                "call_line":caller_info["line"]
            })
        return new_mappings
    
    def _parse_arg_node(self,arg_node):
        """解析参数节点，提取可读的参数名称/值"""
        if isinstance(arg_node,ast.Name):
            return arg_node.id
        elif isinstance(arg_node,ast.Attribute):
            return ast.unparse(arg_node)
        elif isinstance(arg_node,ast.Constant):
            return f"constant({arg_node.value})"
        elif isinstance(arg_node,ast.BinOp):
            return ast.unparse(arg_node)[:100]
        elif isinstance(arg_node,ast.Call):
            return ast.unparse(arg_node)[:100]
        else:
            return ast.unparse(arg_node)[:100] if hasattr(ast,"unparse") else "unknown"
        
    def print_call_chains(self):
        """打印所有调用链（可视化）"""
        print("=" * 80)
        print(f"目标函数: {self.all_call_chains[0]['chain'][0] if self.all_call_chains else 'None'}")
        print("=" * 80)
        for idx, chain in enumerate(self.all_call_chains):
            print(f"\n【调用链 {idx+1}】")
            print(f"路径: {' → '.join(chain['chain'])}")
            print(f"结束类型: {chain['end_type']}")
            print("参数映射:")
            for mapping in chain["param_mappings"]:
                print(f"  层级{mapping['level']}: {mapping['called_param']} ← {mapping['call_arg']} "
                      f"({mapping['call_file']}:{mapping['call_line']})")
        
if __name__=="__main__":
    SGLANG_REPO="/home/changrui/sglang"
    analyzer=RecursiveCallChainAnalyzer(SGLANG_REPO)
    analyzer.analyze_repo()
    all_chains=analyzer.trace_all_call_chains("flash_attention_kernel")
    print("===所有调用链===")
    for idx,chain in enumerate(all_chains):
        print(f"链路{idx+1}: {' → '.join(chain['chain'])}")
        print("参数映射:")
        for mapping in chain["param_mappings"]:
            print(f"  层级{mapping['level']}: {mapping['called_param']} ← {mapping['call_arg']} (文件: {mapping['call_file']})")
        print("-" * 50)

