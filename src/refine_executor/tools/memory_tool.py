import json
import traceback
import uuid

from typing import Dict,List,Optional,Any
import os

class OptimizationNode:
    def __init__(
        self,
        parent_node_id:Optional[str]=None,
        source_code:str="",
        extension_code:str="",
        setup_code:str="",
        optimization_step:int=0,
        optimization_info:Dict=None
    ):
        self.node_id=str(uuid.uuid4())
        self.parent_node_id=parent_node_id
        self.child_node_ids:list[str]=[]
        self.source_code=source_code
        self.extension_code=extension_code
        self.setup_code=setup_code
        self.optimization_step=optimization_step
        self.optimization_info=optimization_info or {}
        self.static_evaluation_report: Dict = None      # 静态分析（LLM）
        self.dynamic_evaluation_report: Dict = None
        self.status="pending"
        self.retry_count=0
    
    def get_keys(self)->List[str]:
        keys=["source_code","extension_code","setup_code","static_evaluation_report","dynamic_evaluation_report","optimization_info"]
        return keys

class OptimizationTreeMemory:
    def __init__(self,fixed_optimization_list:List[str]):
        self.fixed_optimization_list=fixed_optimization_list
        self.node_store:Dict[str,OptimizationNode]={}
        self.root_node_id:Optional[str]=None
        self.current_node_id:Optional[str]=None

    def init_root_node(self,source_code,extension_code,setup_code)->str:
        root=OptimizationNode(
            parent_node_id=None,
            source_code=source_code,
            extension_code=extension_code,
            setup_code=setup_code
        )
        self.node_store[root.node_id]=root
        self.root_node_id=root.node_id
        self.current_node_id=root.node_id
        return root.node_id
    
    def memory_retrieve(self,key:str)->Any:
        node=self.get_current_node()
        if not node:
            return None
        if key=="source_code":
            return node.source_code
        if key=="extension_code":
            return node.extension_code
        if key=="setup_code":
            return node.setup_code
        if key=="static_evaluation_report":
            return node.static_evaluation_report
        if key=="dynamic_evaluation_report":
            return node.dynamic_evaluation_report
        return node.optimization_info.get(key)
    
    def get_all_keys(self)->List[str]:
        node=self.get_current_node()
        if not node:
            return []
        return node.get_keys()

    def memory_store(self,key:str,value:Any):
        node=self.get_current_node()
        if not node:
            return 
        if key=="source_code":
            node.source_code=value
        elif key=="extension_code":
            node.extension_code=value
        elif key=="setup_code":
            node.setup_code=value
        elif key == "static_evaluation_report":
            node.static_evaluation_report = value
        elif key == "dynamic_evaluation_report":
            node.dynamic_evaluation_report = value
        else:
            node.optimization_info[key]=value
    
    def create_child_node(self,info:Dict=None):
        cur=self.get_current_node()
        child=OptimizationNode(
            parent_node_id=cur.node_id,
            source_code=cur.source_code,
            extension_code=cur.extension_code,
            setup_code=cur.setup_code,
            optimization_step=cur.optimization_step+1,
            optimization_info=info or {}
        )
        self.node_store[child.node_id]=child
        cur.child_node_ids.append(child.node_id)
        self.current_node_id=child.node_id

    def rollback_to_parent_node(self):
        cur=self.get_current_node()
        if cur.parent_node_id:
            cur.status="rolled_back"
            self.current_node_id=cur.parent_node_id
        return {
            "source_code": self.get_current_node().source_code,
            "extension_code": self.get_current_node().extension_code,
            "setup_code": self.get_current_node().setup_code
        }
    
    def get_current_node(self)->Optional[OptimizationNode]:
        return self.node_store.get(self.current_node_id)
    
    def get_optimization_path(self)->List[OptimizationNode]:
        path=[]
        nid=self.current_node_id
        while nid:
            node=self.node_store[nid]
            path.append(node)
            nid=node.parent_node_id
        return path[::-1]

    def mark_current_node_status(self,s:str):
        n=self.get_current_node()
        if n:
            n.status=s
            
class GlobalMemory:
    def __init__(self):
        self.mem={}
        self.load_from_file()

    def load_from_file(self):
        persist_file_path="/home/changrui/refine_executor/src/refine_executor/global_memory.json"
        if os.path.exists(persist_file_path):
            with open(persist_file_path,"r",encoding="utf-8") as f:
                self.mem=json.load(f)
        else:
            self.store_file()

    def memory_store(self,key,value):
        self.mem[key]=value
        self.store_file()

    def memory_retrieve(self,key):
        return self.mem.get(key,"")
    
    def store_file(self):
        try:
            with open("/home/changrui/refine_executor/src/refine_executor/global_memory.json","w",encoding="utf-8") as f:
                json.dump(self.mem,f,ensure_ascii=False,indent=2)
            return True
        except Exception as e:
            print(e)
            traceback.print_exc()
            return False
        
    def memory_exists(self,key):
        if key in self.mem.keys():
            return True
        return False
    
    def get_all_keys(self):
        return list(self.mem.keys())
    
    