def generate_intent_prompt():
    intent_prompts={
            "en": """
            You are an intent recognition expert specializing in the operator kernel assistant scenario. Classify the user's input strictly by the rules below:

            1. Intent Definition (Only two options: code_task / daily_dialog)
            1.1 code_task: Related to operator kernel development, code generation/modification, e.g., "Write CUDA operator", "Fix kernel bug", "Optimize operator performance".
            1.2 daily_dialog: Daily conversation irrelevant to code/operators, e.g., "Hello", "How's the weather", "Thank you".

            2. Judgment Rules
            - Mixed intents (e.g., "Write operator and ask the time"): Prioritize code_task.
            - Ambiguous input (e.g., "Solve this problem"): Default to code_task.
            - Negative sentences (e.g., "Don't write code"): Classify by core requirement.

            3. Output Format (Strict JSON, no extra text)
            {{
                "intent_type": "code_task or daily_dialog",
                "confidence": 0-1 decimal,
                "reason": "1-2 sentences explaining the basis"
            {{

            User Input: {user_input}
            """,
            "cn": """
            你是专注于算子核助手场景的意图识别专家，请严格按以下规则对用户输入进行分类：

            1. 意图定义（仅允许两类：code_task / daily_dialog）
            1.1 code_task：与算子核开发、代码生成/修改相关，例如“编写CUDA算子”“修复内核漏洞”“优化算子性能”。
            1.2 daily_dialog：与代码/算子无关的日常对话，例如“你好”“天气怎么样”“谢谢”。

            2. 判定规则
            - 混合意图（如“写算子并问时间”）：优先归为code_task。
            - 模糊输入（如“解决这个问题”）：默认归为code_task。
            - 否定句式（如“不要写代码”）：按核心需求分类。

            3. 输出格式（严格JSON格式，不允许额外文字）
            {{
                "intent_type": "code_task 或 daily_dialog",
                "confidence": 0-1之间的小数,
                "reason": "1-2句话说明分类依据"
            }}

            用户输入：{user_input}
            """,
            "both": """
            You are a multilingual intent recognition expert for operator kernel assistants. Classify user input (supports Chinese, English, and mixed languages) strictly by the rules below:

            1. Intent Definition (Only two options: code_task / daily_dialog)
            1.1 code_task: Related to operator kernel development, code generation/modification (Chinese examples: "编写CUDA算子", "修复内核漏洞"; English examples: "Write CUDA operator", "Fix kernel bug").
            1.2 daily_dialog: Daily conversation irrelevant to code/operators (Chinese examples: "你好", "天气怎么样"; English examples: "Hello", "How's the weather").

            2. Judgment Rules
            - Mixed intents (e.g., "帮我写operator，顺便问time"): Prioritize code_task.
            - Ambiguous input (e.g., "解决这个problem"): Default to code_task.
            - Negative sentences (e.g., "不要写code，我问天气"): Classify by core requirement.

            3. Output Format (Strict JSON, no extra text)
            {{
                "intent_type": "code_task or daily_dialog",
                "confidence": 0-1 decimal,
                "reason": "1-2 sentences explaining the basis (use the same language as the user's core input)"
            {{

            User Input (支持中英文混合): {user_input}
            """
        }
    return intent_prompts