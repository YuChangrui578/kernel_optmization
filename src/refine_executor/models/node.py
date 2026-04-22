import uuid
from typing import Dict,Optional

class OptimizationNode:
    def __init__(
        self,
        parent_node_id:Optional[str]=None,
        code_snapshot:Dict[str,str]=None,
        optimization_step:int=0,
        optimization_info:Dict=None,
        evaluation_report:Dict=None
    ):
        self.node_id=str(uuid.uuid4())
        self.parent_node_id=parent_node_id
        self.child_node_ids:list[str]=[]
        self.code_snapshot=code_snapshot or {
            "source_code":"",
            "extension_code":"",
            "setup_code":""
        }
        self.optimization_step=optimization_step
        self.optimization_info=optimization_info or {}
        self.evaluation_report=evaluation_report or {}
        self.status="pending"
        self.retry_count=0

    