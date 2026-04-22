from typing import Dict,Optional,List
from langchain_core.documents import Document
from langchain_core.prompts import PromptTemplate
from .code_generation_prompts import generate_ut_code_exist_utils,refine_ut_prompt,generate_chain_context,generate_write_ut_code,generate_rewrite_ut_code_equal,generate_rewrite_ut_code,generate_special_code,refine_simple_prompt,refine_code_correctness_prompt_general,refine_code_compile_prompt_general,init_generator_prompt_ut_ref_general,init_generator_prompt_ut_ref,generate_review_correctness,generate_review_performance,init_generator_prompt,init_generator_no_memory_prompt,refine_code_compile_prompt,refine_code_correctness_prompt,refine_code_performance_prompt
from .intent_prompts import generate_intent_prompt
from .memory_prompts import generate_summary_content_prompt,generate_summary_history_content_prompt,generate_summary_history_personality_prompt,generate_summary_overall_content_prompt,generate_summary_overall_personality_prompt,generate_summary_personality_prompt
from .rag_prompts import generate_rag_code_file_template,generate_rag_code_file_template_kernel,generate_rag_code_url_template,generate_rag_code_url_template_kernel,prompt_rag_code
from .rewrite_prompts import generate_kernel_description_cu,generate_kernel_description_triton,generate_input_output_cu,generate_semantic_context,generate_rewrite_prompt,generate_rewrite_ut_review,generate_rewrite_correctness_review
from .rag_prompts import prompt_rag_code

class PromptManager:
    def __init__(self,language):
        self.language=language

    def get_rewrite_prompt(self)->PromptTemplate:
        rewrite_prompt_template=generate_rewrite_prompt()[self.language]
        rewrite_prompt=PromptTemplate(template=rewrite_prompt_template)
        return rewrite_prompt

    def get_init_prompt(self)->PromptTemplate:
        template=init_generator_no_memory_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_init_prompt_memory(self)->PromptTemplate:
        template=init_generator_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_init_prompt_ut_ref(self)->PromptTemplate:
        template=init_generator_prompt_ut_ref()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_init_prompt_ut_ref_general(self)->PromptTemplate:
        template=init_generator_prompt_ut_ref_general()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    

    def get_history_prompt(self)->PromptTemplate:
        pass

    def get_compile_prompt(self)->PromptTemplate:
        template=refine_code_compile_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_refine_simple_prompt(self)->PromptTemplate:
        template=refine_simple_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_compile_prompt_general(self)->PromptTemplate:
        template=refine_code_compile_prompt_general()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_correctness_prompt(self)->PromptTemplate:
        template=refine_code_correctness_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_correctness_prompt_general(self)->PromptTemplate:
        template=refine_code_correctness_prompt_general()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_performance_prompt(self)->PromptTemplate:
        template=refine_code_performance_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_refine_ut_prompt(self)->PromptTemplate:
        template=refine_ut_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_review_prompt_performance(self)->PromptTemplate:
        template=generate_review_performance()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_review_prompt_correctness(self)->PromptTemplate:
        template=generate_review_correctness()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def convert_rag_data(self,docs:List[Document])->str:
        res=prompt_rag_code(docs=docs,language=self.language)
        return res
        
    def get_summary_content_prompt(self)->PromptTemplate:
        template=generate_summary_content_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_summarize_overall_prompt(self)->PromptTemplate:
        template=generate_summary_overall_content_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_summarize_person_prompt(self)->PromptTemplate:
        template=generate_summary_personality_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_summarize_overall_personality(self)->PromptTemplate:
        template=generate_summary_overall_personality_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_summarize_content_summary_prompt(self)->PromptTemplate:
        template=generate_summary_history_content_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_summarize_content_and_summary_prompt(self)->PromptTemplate:
        template=generate_summary_history_personality_prompt()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_special_code_prompt(self)->PromptTemplate:
        template=generate_special_code()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_rewrite_ut_code_prompt(self)->PromptTemplate:
        template=generate_rewrite_ut_code()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_rewrite_ut_code_equal_prompt(self)->PromptTemplate:
        template=generate_rewrite_ut_code_equal()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_write_ut_code_prompt(self)->PromptTemplate:
        template=generate_write_ut_code()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_chain_context_prompt(self)->PromptTemplate:
        template=generate_chain_context()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_rewrite_correctness_review_prompt(self)->PromptTemplate:
        template=generate_rewrite_correctness_review()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_rewrite_ut_review_prompt(self)->PromptTemplate:
        template=generate_rewrite_ut_review()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_semantic_prompt(self)->PromptTemplate:
        template=generate_semantic_context()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_input_output_cu_prompt(self)->PromptTemplate:
        template=generate_input_output_cu()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt
    
    def get_kernel_description_triton_prompt(self)->PromptTemplate:
        template=generate_kernel_description_triton()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_kernel_description_cu_prompt(self)->PromptTemplate:
        template=generate_kernel_description_cu()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt

    def get_rewrite_ut_code_exist_utils_prompt(self)->PromptTemplate:
        template=generate_ut_code_exist_utils()[self.language]
        prompt=PromptTemplate(template=template)
        return prompt