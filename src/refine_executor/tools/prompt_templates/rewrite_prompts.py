def generate_rewrite_prompt():
    prompt_dict={
        "cn":"""你是一个prompt的重写高手，现在具有一个prompt需要让你重写，需严格遵循核心目标与约束条件，确保输出内容精准适配LLM的理解与执行逻辑：
        一、重写核心目标（需优先解决的问题）
        1. 精准筛选关联资源：当前已提取的文本文档、代码文档、历史对话记录及记忆信息中，可能存在与待解决问题无关的内容。重写后的Prompt保留与用户核心需求相关的信息或代码，彻底剔除冗余、无关内容，存在于原prompt中的代码如果相关，不进行重写或总结，需要重写后的prompt中的特定位置出现
        2. 新增问题分解步骤：在重写后的Prompt中加入“用户问题初步分解环节”，基于原prompt中的用户需求，你将要去分解问题，在特定的位置列出基于该问题的解决步骤，为后续代码生成/修复提供清晰指引。
        二、重写约束条件（需保留的核心要素）
        重写后的Prompt必须完整保留以下内容，确保功能与结构一致性：
        - 身份判定信息：明确LLM的角色定位（如“代码开发助手”“算子核专家”等）及核心专长范围，在重写后的prompt中出现。
        - 输入输出结构：维持原有的输入参数格式（如用户问题占位符、资源引用方式）与输出内容规范（如代码呈现形式、说明文本要求），在重写后的prompt中具有其标准的输入和输出形式，输出的形式仅为代码，不带任何其他文本，仅为可执行的代码。
        - 核心功能解释：清晰说明Prompt的应用场景（代码生成/修复）、适用范围及核心价值，在重写后的prompt中将要体现。
        三、重写操作指引（LLM执行提示）
        在实际重写Prompt时，需遵循“指令明确化、逻辑线性化、约束可视化”原则：
        - 用“必须/禁止”等确定性词汇替代模糊表述，例如将“可能无关”明确为“需逐一校验资源关联性，无关内容直接剔除”。
        - 将“问题分解步骤”设为前置强制环节，用编号列表明确分解维度（如1.问题类型判定 2.核心需求提炼 3.技术约束梳理 4.关联资源匹配）。
        待重写的原始Prompt内容：{prompt}
        输出的需要是重写后的prompt,仅输出重写后的prompt（包含各种信息，如代码,对于原prompt中的与需求有关的代码需要原封不动的出现在重写后的prompt中，分解步骤，约束条件等也十分重要，重写后的prompt中需包含这些内容）
        注意：重写后的prompt需要的结果是可以直接用于LLM中，所以在重写后的prompt中，不要存在任何有关于重写的相关内容，不要被发现该重写后的prompt是经过重写的。重写后的prompt均为英文
        """,
        'en':"""
        You are an expert in prompt rewriting. Now you have a prompt that needs to be rewritten. You must strictly follow the core objectives and constraints to ensure the output is precisely tailored to the LLM's understanding and execution logic:
        I. Core Rewriting Objectives (Priority Issues to Resolve)
        Precisely Filter Relevant Resources: The currently extracted text documents, code files, historical conversation records, and memory data may contain content irrelevant to the problem to be solved. The rewritten prompt must retain only information or code associated with the user’s core needs and completely eliminate redundant, unrelated content. If code in the original prompt is relevant, do not rewrite or summarize it—ensure it appears in a designated position in the rewritten prompt.
        Add Problem Decomposition Steps: Incorporate a Preliminary User Problem Decomposition Section in the rewritten prompt. Based on the user’s requirements in the original prompt, you must decompose the problem and list clear solution steps in a designated position to provide explicit guidance for subsequent code generation/debugging.
        II. Rewriting Constraints (Core Elements to Retain)
        The rewritten prompt must fully preserve the following content to ensure functional and structural consistency:
        Identity Definition: Clearly state the LLM’s role positioning (e.g., "code development assistant", "kernel operator expert") and core expertise scope; this must appear in the rewritten prompt.
        Input/Output Structure Requirements: Maintain the original input parameter format (e.g., user question placeholders, resource referencing methods) and output content specifications (e.g., code presentation format, descriptive text requirements). The rewritten prompt must include standardized input and output formats. The output shall be code only, with no additional text whatsoever, and must be executable code.
        Core Function Explanation: Clearly specify the prompt’s application scenarios (code generation/debugging), scope of application, and core value; this must be reflected in the rewritten prompt.
        III. Rewriting Guidelines (Execution Instructions for LLM)
        When rewriting the prompt in practice, adhere to the principles of explicit instructions, linear logic, and visualized constraints:
        Replace ambiguous expressions with definitive terms such as "must/prohibit". For example, revise "may be irrelevant" to "must verify resource relevance one by one and directly eliminate unrelated content".
        Designate the Problem Decomposition Steps as a mandatory pre-step, and use a numbered list to clarify decomposition dimensions (e.g., 1. Problem type identification; 2. Core requirement extraction; 3. Technical constraint sorting; 4. Relevant resource matching).
        Original Prompt to Be Rewritten: {prompt}
        The output must be the rewritten prompt, and only the rewritten prompt is to be output (including all information such as code; the code in the original prompt that is relevant to the requirements must appear in the rewritten prompt exactly as it is; decomposition steps, constraints and other elements are also of great importance and must be included in the rewritten prompt).
        Note: The resulting rewritten prompt must be directly usable in an LLM. Therefore, the rewritten prompt must not contain any content related to the rewriting process itself and must not reveal that it has been rewritten.
        All rewritten prompts shall be in English.
        """
    }
    return prompt_dict

def generate_rewrite_correctness_review():
    prompt_dict={
        "en":"""
        Please conduct a professional static review on the three Python‑C++ extension code segments based on the provided error information `review`:
        1. `source_code`: concrete implementation of the CPU kernel
        2. `extension_code`: Python‑C++ binding code
        3. `setup_code`: compilation configuration code

        These codes implement a series of CPU kernel operations. `source_code` contains the core kernel logic; `extension_code` and `setup_code` are used to compile the kernel into a Python module for subsequent unit testing.

        Requirements:
        - Accurately locate the problematic module and analyze the root cause.
        - Focus on kernel implementation logic, binding correctness, and compilation configuration rationality.
        - Only output textual review content; do not output modified or replacement code.
        - Output a standardized review report.
        
        Description of the kernel to be implemented: {description}
        The input information to be implemented in the kernel is: {input}
        The output information to be implemented in the kernel is: {output}

        Input:
        source_code: {source_code}
        extension_code: {extension_code}
        setup_code: {setup_code}
        review: {review}

        Output:
        report:
""",
        "cn":"""
        请基于提供的错误信息 review，对三段 Python‑C++ 扩展代码进行专业静态审查：
        source_code：CPU kernel 的具体实现代码
        extension_code：Python‑C++ 绑定代码
        setup_code：编译配置代码
        上述代码实现一系列 CPU kernel 相关操作。其中 source_code 为 CPU kernel 核心逻辑实现，extension_code 与 setup_code 用于将其编译为 Python 模块，为后续单元测试（UT）做准备。
        要求：
        精准定位问题所属模块，分析问题原因
        重点关注 kernel 实现逻辑、绑定正确性、编译配置合理性
        仅输出文本形式的审查内容，不输出修改后的代码
        对于需实现kernel的描述为:{description}
        对于需实现kernel中的input信息为:{input}
        对于需实现kernel中的output信息为:{output}
        输出规范的审查报告
        输入：source_code：{source_code}extension_code：{extension_code}setup_code：{setup_code}review：{review}
        输出:report：
        
        """
        
    }
    return prompt_dict

def generate_rewrite_ut_review():
    prompt_dict={
        "en":"""
        Please conduct a professional static review on the unit test code ut_code based on the provided error information review.
        The ut_code is designed to test the functional consistency between the self-developed CPU Kernel and the Triton Kernel running on Intel XPU. The correctness of the CPU Kernel is determined by whether its results are consistent with those of the Triton Kernel.Important Note: The CPU Kernel has been compiled into a Python method, and its internal implementation code is not visible during the review. Only the outer unit test code ut_code will be analyzed.
        Requirements:
        Accurately locate the problematic positions in the test code
        Clearly analyze the root causes of issues
        Focus on the result comparison logic between CPU Kernel and Triton Kernel (Intel XPU device), device adaptation logic, data validation logic, test flow correctness, and rationality of input/output construction
        Only review based on the visible ut_code; do not assume or infer the internal implementation of the CPU Kernel
        Only output textual review report; DO NOT output any modified, fixed or replacement code
        Output a standardized and structured review report
        Description of the kernel to be implemented: {description}
        The input information to be implemented in the kernel is: {input}
        The output information to be implemented in the kernel is: {output}

        Input：ut_code: {ut_code}review: {review}
        Output:report：
        Note: The comparison between the self-developed CPU Kernel and the Triton Kernel must not be modified. The ultimate goal remains to compare the consistency of the results between the CPU Kernel and the Triton Kernel.
""",
        "cn":"""
        请基于提供的错误信息 review，对待审查的单元测试代码 ut_code 进行专业静态审查。该 ut_code 用于测试自研 CPU Kernel 与 Intel XPU 上运行的 Triton Kernel 功能一致性，CPU Kernel 的正确性以与 Triton Kernel 的运行结果是否一致作为判定标准。重要注意事项：当前 CPU Kernel 已被编译为 Python 方法，无法查看其内部具体实现代码，审查过程中仅针对外层单元测试代码 ut_code 进行分析。
        审查要求：
        精准定位测试代码中的问题位置
        清晰分析问题产生原因
        重点关注 CPU Kernel 与 Triton Kernel（Intel XPU 设备）的结果比对逻辑、设备适配逻辑、数据校验逻辑、测试流程正确性、输入输出构造合理性
        仅基于可见的 ut_code 进行审查，不假设、不推断 CPU Kernel 内部实现
        仅输出文本形式的审查报告，不输出任何修改后的代码、修复代码、替换代码
        输出规范、结构化的审查报告
        对于需实现kernel的描述为:{description}
        对于需实现kernel中的input信息为:{input}
        对于需实现kernel中的output信息为:{output}
        输入：ut_code：{ut_code}review：{review}
        输出:report：
        注意：对于自研CPU kernel和Triton Kernel的比较不能修改，最终的目标还是去比较CPU kernel和Triton Kernel的结果的一致性，而且不要修改Triton Kernel的代码，我们能否保证Triton Kernel的正确性的，绝对不能修改Triton Kernel
        """
    }
    return prompt_dict

def generate_semantic_context():
    prompt_dict={
        "en":"""
You are a top-tier expert in SGLang and Triton kernels.

Analyze the Triton kernel below and provide a complete semantic explanation:

REQUIRED OUTPUT ITEMS FOR EVERY INPUT & OUTPUT:
1. Meaning (what it is)
2. Tensor Shape (if applicable)
3. Role in model inference
4. Real usage in LLM

Kernel: {kernel_name}
File: {file}

Code:
{code}

Call Chains:
{chain_info}

OUTPUT STRICT JSON ONLY, NO extra text.

JSON FORMAT:
{{
  "kernel": "{kernel_name}",
  "inputs": [
    {{
      "name": "parameter name",
      "meaning": "clear explanation",
      "shape": "tensor shape",
      "inference_role": "role in forward"
    }}
  ],
  "outputs": [
    {{
      "name": "output tensor name",
      "meaning": "what it represents",
      "shape": "tensor shape",
      "inference_role": "how it is used"
    }}
  ]
}}
""",
"cn":"""
你是SGLang和Triton内核领域的顶级专家。

分析下面的Triton内核，并提供完整的语义说明：

对每个输入和输出的必填输出项：
1. 含义（是什么）
2. 张量形状（如适用）
3. 在模型推理中的作用
4. 在大语言模型中的实际用途

内核：{kernel_name}
文件：{file}

代码：
{code}

调用链：{chain_info}

仅输出严格的JSON，无额外文本。

JSON格式：
{{
  "kernel": "{kernel_name}",
  "inputs": [
    {{
      "name": "parameter name",
      "meaning": "clear explanation",
      "shape": "tensor shape",
      "inference_role": "role in forward"
    }}
  ],
  "outputs": [
    {{
      "name": "output tensor name",
      "meaning": "what it represents",
      "shape": "tensor shape",
      "inference_role": "how it is used"
    }}
  ]
}
"""
    }
    return prompt_dict

def generate_input_output_cu():
    prompt_dict={
        "en":"""
        You are a top-tier expert in SGLang and CUDA kernels.
Analyze the CUDA kernel below and provide a complete semantic explanation:

REQUIRED OUTPUT ITEMS FOR EVERY INPUT & OUTPUT:
1. Meaning (what it is)
2. Tensor Shape (if applicable)
3. Role in model inference
4. Real usage in LLM

Kernel: {kernel_name}
Code:
{kernel_code}

Note: There may be more than one kernel in the above code, not just {kernel_name}. Comments describing the tensor shapes of inputs and outputs may be present in the code and can be used to assist the analysis of inputs and outputs.

OUTPUT STRICT JSON ONLY, NO extra text.

JSON FORMAT:
{{
"kernel": "{kernel_name}",
"inputs": [
{{
"name": "parameter name",
"meaning": "clear explanation",
"shape": "tensor shape",
"inference_role": "role in forward"
}}
],
"outputs": [
{{
"name": "output tensor name",
"meaning": "what it represents",
"shape": "tensor shape",
"inference_role": "how it is used"
}}
]
}}
""",
        "cn":"""
            你是 SGLang 和 cuda内核领域的顶级专家。
分析下面的 cuda内核，并提供完整的语义说明：
对每个输入和输出的必填输出项：
1.	含义（是什么）
2.	张量形状（如适用）
3.	在模型推理中的作用
4.	在大语言模型中的实际用途
内核：{kernel_name}
代码：
{kernel_code}
注意：上述代码中可能不仅仅有一个内核，可能不止只有{kernel_name}这一个kernel，并且在代码中，对于输入和输出的张量形状，可能具有相应的注释进行阐述，可以结合注释进行对输入和输出的分析
仅输出严格的 JSON，无额外文本。
JSON 格式：
{{
"kernel": "{kernel_name}",
"inputs": [
{{
"name": "parameter name",
"meaning": "clear explanation",
"shape": "tensor shape",
"inference_role": "role in forward"
}}
],
"outputs": [
{{
"name": "output tensor name",
"meaning": "what it represents",
"shape": "tensor shape",
"inference_role": "how it is used"
}}
]
}}

"""
    }
    return prompt_dict

def generate_kernel_description_triton():
    context_dict={
        "cn":"""请基于我所给的kernel_name:{kernel_name}，以及该kernel对应的{triton_code}，现需要将其写成cpu kernel(cpp code)，基于上述信息对该kernel进行描述,不需要像总结或者介绍性的描述，而是kernel在cpu上运行的流程，生成其伪代码和相关注释""",
        "en":"""Based on the given {kernel_name} and its corresponding {triton_code}, it is now required to convert it into a CPU kernel(cpp code). Using the above information, describe the execution flow of this kernel on the CPU — not in a summarizing or introductory manner, but as the actual runtime process of the kernel on the CPU — and generate its pseudocode along with relevant comments."""
    }
    return context_dict

def generate_kernel_description_cu():
    context_dict={
        "cn":"""请基于我所给的kernel_name:{kernel_name}，以及该kernel对应的{cu_code}，现需要将其写成cpu kernel(cpp code)，基于上述信息对该kernel进行描述,不需要像总结或者介绍性的描述，而是kernel在cpu上运行的流程，生成其伪代码和相关注释""",
        "en":"""Based on the given {kernel_name} and its corresponding {cu_code}, it is now required to convert it into a CPU kernel(cpp code). Using the above information, describe the execution flow of this kernel on the CPU — not in a summarizing or introductory manner, but as the actual runtime process of the kernel on the CPU — and generate its pseudocode along with relevant comments."""
    }
    return context_dict

