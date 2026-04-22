from typing import Dict,List,Optional,Any
from .node import OptimizationNode

class OptimizationTreeMemory:
    def __init__(self,fixed_optimization_list:List[str]):
        self.fixed_optimization_list=fixed_optimization_list
        self.node_store:Dict[str,OptimizationNode]={}
        self.root_node_id:Optional[str]=None
        self.current_node_id:Optional[str]=None

    def init_root_node(self,initial_code:Dict[str,str])->str:
        root=OptimizationNode(parent_node_id=None,code_snapshot=initial_code)
        self.node_store[root.node_id]=root
        self.root_node_id=root.node_id
        self.current_node_id=root.node_id
        return root.node_id
    
    def retrieve(self,key:str)->Any:
        node=self.get_current_node()
        if not node:
            return None
        if key in node.code_snapshot:
            return node.code_snapshot[key]
        if key=="code_evaluation_report":
            return node.evaluation_report
        return node.optimization_info.get(key)
    
    def store(self,key:str,value:Any):
        node=self.get_current_node()
        if not node:
            return 
        if key in node.code_snapshot:
            node.code_snapshot[key]=value
        elif key=="code_evaluation_report":
            node.evaluation_report=value
        else:
            node.optimization_info[key]=value
    
    def create_child_node(self,info:Dict=None):
        cur=self.get_current_node()
        child=OptimizationNode(
            parent_node_id=cur.node_id,
            code_snapshot=cur.code_snapshot.copy(),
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
        return self.get_current_node().code_snapshot
    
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
            