from tools.chatopenai import LLM_Callable
from tools.web_tool import backup_proxy_in_process,clear_proxy_in_process,restore_proxy_in_process
import os
print(os.environ)
import pdb;pdb.set_trace()
proxy_backup={
    "http_proxy":"http://proxy-dmz.intel.com:912",
    "https_proxy":"http://proxy-dmz.intel.com:912"
}
proxy_backup=restore_proxy_in_process(proxy_backup=proxy_backup)
performance_model=LLM_Callable(
    base_url="https://api.zhizengzeng.com/v1/",
    api_key="sk-zk2843553fc94eafe1db3be0db8ae588851664de0cca1af4",
    model_name="MiniMax-M2.7"
)
proxy_backup=clear_proxy_in_process(proxy_backup=proxy_backup)
proxy_backup=backup_proxy_in_process(proxy_backup=proxy_backup)
result=performance_model.invoke("hello")

print(result)   