import ast
import os
from collections import defaultdict,deque
import json
import pickle
import time
import traceback
from refine_executor.tools.prompt_templates import PromptManager

class SenmanticAnalyzer:
    def __init__(self,repo_root,cache_dir="/home/changrui/AI_Coding/scan_repo/.scan_cache"):
        self.repo_root = repo_root
        self.call_graph = defaultdict(list)
        self.func_defs = {}
        self.class_defs = {}
        self.func_to_class = dict()

        self.class_attrs = {}
        self.attr_definition_code = {}
        self.attr_source_chain = {}

        self.all_chains = []

        self.cache_dir=cache_dir
        self.cache_path=os.path.join(cache_dir,"ast_cache.pkl")
        os.makedirs(cache_dir,exist_ok=True)
    
    def save_cache(self):
        cache_data={
            "call_graph": self.call_graph,
            "func_defs": self.func_defs,
            "class_defs": self.class_defs,
            "func_to_class": self.func_to_class,
            "class_attrs": self.class_attrs,
            "attr_definition_code": self.attr_definition_code,
            "attr_source_chain": self.attr_source_chain,
        }
        with open(self.cache_path,"wb") as f:
            pickle.dump(cache_data,f)
        print("缓存已保存")

    def load_cache(self):
        if not os.path.exists(self.cache_path):
            return False
        try:
            with open(self.cache_path,"rb") as f:
                data=pickle.load(f)
            self.call_graph = data["call_graph"]
            self.func_defs = data["func_defs"]
            self.class_defs = data["class_defs"]
            self.func_to_class = data["func_to_class"]
            self.class_attrs = data["class_attrs"]
            self.attr_definition_code = data["attr_definition_code"]
            self.attr_source_chain = data["attr_source_chain"]
            return True
        except:
            return False

    def analyze_repo(self,force_rescan=False):
        """全仓库扫描，构建调用图谱"""
        if not force_rescan and self.load_cache():
            return self.call_graph,self.func_defs

        for root,_,files in os.walk(self.repo_root):
            for file in files:
                if not file.endswith(".py"):
                    continue
                if any(p in root for p in ["tests", "docs", "build", "dist", "__pycache__", "test"]):
                    continue
                file_path=os.path.join(root,file)
                try:
                    self._parse_file(file_path)
                except:
                    continue
        self.save_cache()
        print(f"[✅] Scan finished. attrs: {len(self.attr_source_chain)}")
        

    def _parse_file(self,file_path):
        with open(file_path,"r",encoding="utf-8-sig") as f:
            code=f.read()
        tree=ast.parse(code)
        self._add_parent(tree)
        self._scan_class_and_attributes(tree,file_path,code)
        # self._scan_all(tree,file_path,code)

    def _add_parent(self,node):
        for child in ast.iter_child_nodes(node):
            child.parent=node
            self._add_parent(child)

    def _scan_all(self, tree, file_path, full_code):
        lines = full_code.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                cls_name = node.name
                self.class_defs[cls_name] = {
                    "file": file_path,
                    "code": ast.get_source_segment(full_code, node)
                }
                for sub in ast.walk(node):
                    if isinstance(sub, ast.FunctionDef):
                        self.func_to_class[sub.name] = cls_name

            if isinstance(node, ast.Assign):
                try:
                    for t in node.targets:
                        attr_path = self._get_full_attr_path(t)
                        if attr_path and isinstance(node.value, ast.Call):
                            val_code = ast.unparse(node.value)
                            self.attr_source_chain[attr_path] = {
                                "source_line": lines[node.lineno-1].strip() if node.lineno-1 < len(lines) else val_code,
                                "file": file_path,
                                "lineno": node.lineno
                            }
                except Exception as e:
                    print(e)
                    traceback.print_exc()
                    raise

            if isinstance(node, ast.FunctionDef):
                fname = node.name
                fcode = ast.get_source_segment(full_code, node)
                args = [a.arg for a in node.args.args] if node.args.args else []
                self.func_defs[fname] = (file_path, fcode, args)

            if isinstance(node, ast.Call):
                called = self._get_called_name(node.func)
                if called:
                    caller = self._get_enclosing_func(node)
                    self.call_graph[called].append({
                        "caller": caller,
                        "file": file_path,
                        "args": node.args,
                        "code": ast.get_source_segment(full_code, node),
                        "line": node.lineno,
                    })

    def _scan_class_and_attributes(self,tree,file_path,full_code):
        lines=full_code.splitlines()
        for node in ast.walk(tree):
            if isinstance(node,ast.ClassDef):
                cls=node.name
                self.class_defs[cls] = {"file": file_path}
                for sub in ast.walk(node):
                    if isinstance(sub, ast.FunctionDef):
                        fname = sub.name
                        key = (cls, fname)
                        self.func_to_class[key] = cls
                
            
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Assign):
                        try:
                            for t in sub.targets:
                                left = self._get_expr_path(t)
                                if not left:
                                    continue
                                right = self._get_expr_path(sub.value)
                                right_raw = ast.unparse(sub.value).strip()
                                line = lines[sub.lineno - 1].strip() if 0 <= sub.lineno-1 < len(lines) else right_raw
                                self.attr_source_chain[left] = {
                                    "right": right,
                                    "right_raw": right_raw,
                                    "line": line,
                                    "class": cls,
                                    "file": file_path
                                }
                                attr_name = left.split(".")[-1]

                                # 【修复】安全赋值，兼容普通 dict
                                if cls not in self.class_attrs:
                                    self.class_attrs[cls] = {}
                                if cls not in self.attr_definition_code:
                                    self.attr_definition_code[cls] = {}

                                self.class_attrs[cls][attr_name] = file_path
                                self.attr_definition_code[cls][attr_name] = {
                                    "definition": line,
                                    "context": ""
                                }
                        except Exception as e:
                            print(e)
                            traceback.print_exc()
                            raise 

            if isinstance(node, ast.FunctionDef):
                fname = node.name
                fcode = ast.get_source_segment(full_code, node)
                args = [a.arg for a in node.args.args] if node.args.args else []
                self.func_defs[fname] = (file_path, fcode, args)

            if isinstance(node, ast.Call):
                called = self._get_called_name(node.func)
                if called:
                    caller = self._get_enclosing_func(node)
                    cls = self._get_enclosing_class(node)
                    self.call_graph[called].append({
                        "caller": caller,
                        "class":cls,
                        "file": file_path,
                        "args": node.args,
                        "code": ast.get_source_segment(full_code, node),
                        "line": node.lineno
                    })

    def _get_expr_path(self, node):
        if isinstance(node, ast.Attribute):
            parts = []
            cur = node
            while isinstance(cur, ast.Attribute):
                parts.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name):
                parts.append(cur.id)
            else:
                return None
            return ".".join(reversed(parts))
        elif isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Constant):
            return f"const({node.value})"
        elif isinstance(node, ast.Call):
            if self._get_called_name(node.func) is None:
                return "(...)"
            return self._get_called_name(node.func) + "(...)"
        return None
    
    def _get_full_attr_path(self, node):
        parts = []
        current = node
        while isinstance(current, ast.Attribute):
            parts.insert(0, current.attr)
            current = current.value
        if isinstance(current, (ast.Name)):
            parts.insert(0, getattr(current, 'id'))
        return ".".join(parts) if parts else None
    
    def _get_nested_attr(self, node):
        """
        把 AST 节点转成完整路径字符串：
        self.xxx → "self.xxx"
        a.b.c → "a.b.c"
        """
        parts = []
        current = node
        while isinstance(current, ast.Attribute):
            parts.append(current.attr)
            current = current.value

        if isinstance(current, ast.Name):
            parts.append(current.id)
        else:
            return None

        return ".".join(reversed(parts))
    
    def _get_enclosing_class(self, node):
        """向上遍历AST，找到当前节点所属的类"""
        current = node
        while current:
            if isinstance(current, ast.ClassDef):
                return current.name
            current = getattr(current, "parent", None)
        return None

    def _get_called_name(self,n):
        if isinstance(n,ast.Name):
            return n.id
        if isinstance(n,ast.Attribute):
            return n.attr
        if isinstance(n,ast.Subscript):
            return self._get_called_name(n.value)
        return None
    
    def _get_enclosing_func(self,n):
        current=n
        while current is not None:
            if isinstance(current,ast.FunctionDef):
                return current.name
            current=getattr(current,"parent",None)
        return "global"
    
    def _parse_attribute_chain(self, node):
        """
        解析 self.req_to_token → ["self", "req_to_token"]
        解析 a.b.c → ["a", "b", "c"]
        """
        chain = []
        cur = node
        while isinstance(cur, ast.Attribute):
            chain.append(cur.attr)
            cur = cur.value

        if isinstance(cur, ast.Name):
            chain.append(cur.id)
        else:
            return None

        return list(reversed(chain))

    def _get_func_ast(self, func_name):
        import pdb;pdb.set_trace()
        if func_name not in self.func_defs:
            return None
        try:
            file_path, code, _ = self.func_defs[func_name]
            return ast.parse(code).body[0]
        except:
            return None

    def trace_full_semantic(self, kernel_name,target_class,max_chain=3):
        chains = []
        callers = self.call_graph.get(kernel_name, [])
        valid = []

        for c in callers:
            try:
                cls = c.get("class")
                fname = c.get("caller")
                if not cls or not fname:
                    continue
                if target_class and cls != target_class:
                    continue
                # 【关键】从 (类, 方法) 取归属，不会再混淆
                if (cls, fname) not in self.func_to_class:
                    continue
                valid.append(c)
            except Exception as e:
                print(e)
                traceback.print_exc()
                continue
        for v in valid:
            vars_info = self._extract_deep_var_semantics_test(kernel_name, v)
            full_method_code = ""
            try:
                with open(v["file"], "r", encoding="utf-8", errors="ignore") as f:
                    tree = ast.parse(f.read())
                for c in ast.walk(tree):
                    if isinstance(c, ast.ClassDef) and c.name == v["class"]:
                        for m in c.body:
                            if isinstance(m, ast.FunctionDef) and m.name == v["caller"]:
                                full_method_code = ast.unparse(m)
                                break
                        break
            except:
                full_method_code = ""
            chains.append({
                "path": [kernel_name, v["caller"]],
                "class": v["class"],
                "vars": vars_info,
                "file": v["file"],
                "full_code":full_method_code
            })

        self.all_chains = chains if chains else [{
            "path": [kernel_name],
            "note": "no valid class-method caller"
        }]
        if len(chains)>=3:
            self.all_chains=chains[:max_chain]
        else:
            self.all_chains = chains

    def _extract_var_semantics(self, callee, caller, caller_func):
        res = []
        callee_args = self.func_defs.get(callee, ("", "", []))[2]
        args = caller["args"]
        caller_class = self.func_to_class.get(caller_func)

        for idx, arg_node in enumerate(args):
            expr_str = ast.unparse(arg_node).strip()
            info = {
                "kernel_param": callee_args[idx] if idx < len(callee_args) else f"arg{idx}",
                "expr": expr_str[:200],
                "type": self._infer_type(arg_node),
                "class": caller_class,
                "definition": "",
                "context": "",
                "dtype": "",
                "full_chain": expr_str,
            }
            current = expr_str
            try:
                for _ in range(6):
                    if current not in self.attr_source_chain:
                        break

                    entry = self.attr_source_chain[current]
                    info["final_def"] = entry["line"]
                    current = entry["right"]
                    info["source_chain"].append(current)

                    # 解析 dtype
                    line = info["final_def"].lower()
                    if "torch.zeros" in line or "torch.empty" in line or "torch.ones" in line:
                        if "int32" in line: info["dtype"] = "int32"
                        elif "int64" in line: info["dtype"] = "int64"
                        elif "float16" in line: info["dtype"] = "float16"
                        if "(" in line and ")" in line:
                            info["shape"] = line.split("(")[1].split(")")[0]
            except Exception as e:
                print(e)
                traceback.print_exc()
                raise

            res.append(info)
        import pdb;pdb.set_trace()
        return res

   
    def _extract_deep_var_semantics_test(self, callee, caller_entry):
        res = []
        callee_args = self.func_defs.get(callee, ("", "", []))[2]
        args = caller_entry["args"]
        caller_class = caller_entry.get("class")

        for idx, arg_node in enumerate(args):
            raw = ast.unparse(arg_node).strip()
            info = {
                "kernel_param": callee_args[idx] if idx < len(callee_args) else f"arg{idx}",
                "expr": raw,
                "class": caller_class,
                
            }
            res.append(info)
        return res
    
    def _infer_type(self,n):
        if isinstance(n,ast.Name):
            return "variable"
        if isinstance(n,ast.Attribute):
            return "class_attribute"
        if isinstance(n,ast.Constant):
            return "constant"
        if isinstance(n,ast.Call):
            return "function_call"
        return "expression"
    
    def _find_variable_source(self,n,file):
        if isinstance(n,ast.Name):
            return f"variable {n.id} in {file}"
        if isinstance(n,ast.Attribute):
            return f"class attribute {ast.unparse(n)}"
        return ast.unparse(n)[:60]
    
    def build_semantic_prompt(self, kernel_name,language:str="en"):
        kernel = self.func_defs.get(kernel_name, ("", "", []))
        chain_info = json.dumps(self.all_chains, indent=2, ensure_ascii=False)
        prompt_manager=PromptManager(language=language)
        prompt=prompt_manager.get_semantic_prompt()
        prompt=prompt.format(kernl_name=kernel,file=kernel[0],code=kernel[1],chain_info=chain_info)
        
        return prompt,kernel[1]    


