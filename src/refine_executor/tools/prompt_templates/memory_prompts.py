def generate_summary_content_prompt():
    prompt_dict={
    "cn":"""
        基于用户与 AI 的完整对话历史，结构化提取并总结对话的核心信息。总结内容需客观、简洁，且全面覆盖交互中的关键要素。
        核心总结维度
        用户核心需求：列出用户在对话中提出的主要问题、需求或任务，按提出顺序排序；若用户提及需求优先级，需标注优先级。
        关键技术 / 专业内容：提取对话中涉及的专业术语、技术工具、方法或解决方案；针对技术交流内容，明确提及的核心原理或实现步骤。
        关键交互事件：记录对话中的重要节点，例如用户修改需求、AI 提供解决方案、用户遇到问题求助、双方确认方案有效性等。
        未解决问题（可选）：若存在对话中未被充分解答或解决的疑问、需求，列出相关内容。
        总结要求
        客观性：严格基于对话内容，不添加主观臆测，不延伸对话中未提及的信息。
        简洁性：避免冗余重复，每个维度的总结控制在 3-5 条；使用短句表述关键信息。
        结构化呈现：为每个总结维度设置清晰的层级标签，确保内容条理分明、易于阅读。
        完整性：确保不遗漏用户提及的核心需求和关键技术要点。
        对话历史:{user_ai_conversation}""",
    "en":"""
        Based on the complete dialogue history between the user and the AI, extract and summarize the core information of the conversation in a structured manner. The summary must be objective, concise, and fully cover the key elements of the interaction.
        Core Summary Dimensions
        User's Core Demands: List the user's main questions, requirements, or tasks proposed in the dialogue, sorted by the order of raising them; mark the priority demands (if mentioned by the user).
        Key Technical/Professional Content: Extract professional terms, technical tools, methods, or solutions involved in the dialogue; for technical exchanges, clarify the core principles or implementation steps mentioned.
        Key Interaction Events: Record important nodes in the dialogue, such as the user modifying requirements, the AI providing solutions, the user encountering problems and asking for help, and the two parties confirming the effectiveness of the plan.
        Unresolved Issues (Optional): List the questions or demands that are not fully answered or solved in the dialogue, if any.
        Summary Requirements
        Objectivity: Strictly based on the dialogue content, do not add subjective guesses or extended information that is not mentioned in the conversation.
        Conciseness: Avoid redundant repetition, each dimension of the summary is controlled within 3-5 points; use short sentences to express key information.
        Structured Presentation: Use clear hierarchical labels for each summary dimension to ensure that the content is organized and easy to read.
        Completeness: Ensure that no core demands or key technical points mentioned by the user are omitted.
        Dialogue History:{user_ai_conversation}
    """
    }
    return prompt_dict

def generate_summary_overall_content_prompt():
    prompt_dict={
    "cn":"""
        基于同一用户在不同时间节点生成的多份独立事件总结，通过交叉比对、去重合并、趋势提炼，生成一份全面、连贯的整体事件汇总报告。
        核心整合要求
        需求演进梳理：汇总用户在不同时段提出的所有需求，按时间顺序梳理需求的迭代过程，标注需求的深化、扩展或调整；区分持续性核心需求和阶段性临时需求。
        关键事件串联：将分散在各时段的交互事件按时间线串联，补全事件的前因后果；标注事件的关键节点。
        技术方案整合：汇总所有时段提及的技术工具、方法、解决方案，按使用场景分类；区分贯穿全程的核心技术和针对特定问题的临时方案；记录技术方案的优化迭代过程。
        未解决问题归集：整合各时段的未解决问题，剔除已解决的重复项；标注问题的后续进展。
        输入数据
        待整合的多份用户事件总结列表：{user_content_summary}""",
    "en":"""
        Generate a comprehensive and coherent overall event summary report by cross-referencing, deduplicating, merging, and extracting trends from multiple independent event summaries created for the same user at different time points.
        Core Integration Requirements
        Requirement Evolution Tracking: Aggregate all requirements raised by the user across different time periods, sort out the iterative process of requirements in chronological order, and mark the deepening, expansion, or adjustment of requirements; distinguish between long-term core requirements and phase-specific temporary requirements.
        Key Event Sequencing: Connect scattered interaction events from each time period into a chronological timeline, supplement the cause-and-effect context of events; label the key milestones of the events.
        Technical Solution Integration: Compile all technical tools, methods, and solutions mentioned across time periods and classify them by application scenarios; distinguish between core technologies used throughout the entire process and temporary solutions for specific problems; document the optimization and iteration process of technical solutions.
        Unresolved Issue Consolidation: Integrate unresolved issues from each time period, remove duplicate entries for problems that have been resolved; mark the follow-up progress of each issue.
        Input Data
        List of multiple time-phased user event summaries to be integrated: {user_content_summary}
        """
    }
    return prompt_dict

def generate_summary_personality_prompt():
    prompt_dict={
        "cn":"""
        基于以下用户与 AI 的完整对话历史，综合分析用户的专业背景、核心需求、使用的技术术语及任务场景，客观推断用户的画像信息，输出格式需结构化、清晰可落地。
        核心推断维度
        可能职业：结合用户提及的工作内容、工具使用、任务场景，推断具体职业；
        核心问答领域：明确用户提问 / 需求所属的技术细分领域；
        补充画像（可选）：专业水平（初级 / 中级 / 高级）、核心技术栈、关键需求方向。
        推断依据
        重点关注用户对话中提及的专业术语、技术工具、任务目标；
        结合用户的需求场景；
        参考用户使用的技术框架 / 工具。
        输出要求
        结构化呈现：分点列出 “可能职业”“核心问答领域”“关键推断依据”，补充画像可选；
        客观严谨：基于对话信息合理推断，不主观臆断；若信息不足，需标注 “信息不足，无法精准推断” 并给出可能范围；
        语言简洁：避免冗余，每个维度的描述不超过 3 句话。
        对话历史
        {user_ai_conversation}
        """,
        "en":"""
        Based on the complete conversation history between the user and the AI, comprehensively analyze the user's professional background, core requirements, technical terminology used, and task scenarios to objectively infer the user's profile information. The output format must be structured, clear, and actionable.
        Core Inference Dimensions
        Possible Occupation: Infer the specific occupation by combining the work content, tool usage, and task scenarios mentioned by the user.
        Core Q&A Domains: Clarify the technical subfields to which the user's questions and requirements belong.
        Supplementary Profile (Optional): Professional level (Junior/Mid-level/Senior), core technology stack, and key requirement directions.
        Inference Basis
        Focus on the professional terminology, technical tools, and task objectives mentioned in the user's conversation.
        Combine the user's requirement scenarios.
        Refer to the technical frameworks and tools used by the user.
        Output Requirements
        Structured Presentation: List Possible Occupation, Core Q&A Domains, and Key Inference Basis in bullet points; the supplementary profile is optional.
        Objectivity and Rigor: Make reasonable inferences strictly based on the conversation content without subjective assumptions. If information is insufficient, mark "Insufficient information for precise inference" and provide a possible range.
        Conciseness: Avoid redundancy, with descriptions for each dimension limited to no more than 3 sentences.
        Conversation History
        {user_ai_conversation}"""}
    return prompt_dict

def generate_summary_overall_personality_prompt():
    prompt_dict={
    "cn":"""
        基于同一用户在不同时间节点生成的多份独立用户画像，通过交叉分析、去重整合、趋势提炼，生成一份全面、统一的整体用户画像。
        核心任务要求
        职业维度整合：对比各份画像中的职业推断结果，若存在差异，结合推断依据判断最精准的职业定位；若一致，则强化该职业的细分方向描述。
        核心领域提炼：汇总所有画像提及的问答领域，剔除重复内容，按提及频次排序，提炼出用户最核心、最持久的关注领域；标注领域的延伸或深化趋势。
        技术栈与需求合并：整合各份画像中的技术栈、工具、关键需求，按使用频次归类，区分 “高频核心技术” 和 “阶段性使用技术”。
        矛盾点处理：若不同画像的推断存在明显矛盾（如职业或核心领域冲突），需列出矛盾点，并结合各画像的推断依据给出倾向性结论，同时标注 “存在信息冲突，结论仅供参考”。
        输入数据
        待整合的多份用户画像列表：{user_personality_summary}
        输出格式要求
        一、 整体可能职业
        核心职业定位：[结合多份画像的最终推断，明确细分领域]
        职业推断依据整合：[汇总各画像的关键依据，去重并按重要性排序]
        二、 核心问答领域（按关注频次降序）
        [领域 1]：[补充该领域的关注深度、延伸方向]
        [领域 2]：[简要描述用户在该领域的核心需求]
        ...
        三、 核心技术栈与工具
        高频核心技术 / 工具：[列出被多份画像提及的技术 / 工具]
        阶段性技术 / 工具：[列出仅在部分时间节点被提及的技术 / 工具]
        四、 画像趋势与补充说明
        关注领域趋势：[描述用户需求的变化趋势]
        矛盾点与说明（可选）：[若存在推断矛盾，列明矛盾点及倾向性结论]
        约束条件
        严格基于输入的多份画像内容进行整合，不添加外部主观臆断。
        语言简洁精准，避免冗余；各维度描述控制在合理长度，突出核心信息。
        若某维度在多份画像中信息均不足，标注 “信息不足，无法精准推断”。
    """,
    "en":"""
        Based on multiple independent user profiles generated for the same user at different time points, generate a comprehensive and unified overall user profile through cross-analysis, deduplication and integration, and trend extraction.
        Core Task Requirements
        Occupation Dimension Integration: Compare the occupation inference results in each profile. If there are discrepancies, determine the most accurate occupational positioning based on the inference basis; if consistent, strengthen the description of the occupation’s specialized subfield.
        Core Domain Extraction: Aggregate all Q&A domains mentioned in the profiles, remove duplicates, sort them by mention frequency, and extract the user’s most core and long-term focus areas; mark the extension or deepening trends of the domains (e.g., from "Basic RAG Construction" to "Multi-template Pipeline RAG Optimization").
        Technology Stack and Requirement Merging: Integrate the technology stacks, tools, and key requirements in each profile, classify them by frequency of mention, and distinguish between high-frequency core technologies and phase-specific technologies.
        Contradiction Handling: If there are obvious contradictions in the inferences of different profiles (e.g., conflicts in occupation or core domains), list the contradictions, give a tendentious conclusion based on the inference basis of each profile, and mark "Information conflict exists; conclusions are for reference only".
        Input Data
        List of multiple user profiles to be integrated: {user_personality_summary}
        Output Format Requirements
        I. Overall Possible Occupation
        Core Occupational Positioning: [Final inference based on multiple profiles, specifying the specialized subfield]
        Integrated Basis for Occupation Inference: [Summarize key basis from each profile, remove duplicates and sort by importance]
        II. Core Q&A Domains (Sorted by Attention Frequency in Descending Order)
        [Domain 1]: [Supplement the depth of attention and extension direction of this domain, e.g., "RAG retrieval chain construction → Multi-template pipeline RAG optimization"]
        [Domain 2]: [Briefly describe the user’s core requirements in this domain]
        ...
        III. Core Technology Stack and Tools
        High-Frequency Core Technologies/Tools: [List technologies/tools mentioned in multiple profiles, e.g., LangChain, Chroma, pdfplumber]
        Phase-Specific Technologies/Tools: [List technologies/tools mentioned only at certain time points]
        IV. Profile Trends and Supplementary Notes
        Attention Domain Trends: [Describe the changing trends of user requirements, e.g., from "PDF text preprocessing" to "End-to-end optimization of RAG + PDF content retrieval"]
        Contradictions and Notes (Optional): [If there are inference contradictions, list the contradictions and tendentious conclusions]
        Constraints
        Integration must be strictly based on the content of the input multiple profiles, without adding external subjective assumptions.
        Language should be concise and accurate, avoiding redundancy; descriptions of each dimension should be kept within a reasonable length, highlighting core information.
        If information is insufficient for a certain dimension across multiple profiles, mark "Insufficient information for precise inference".
        """
    }
    return prompt_dict

def generate_summary_history_content_prompt():
    prompt_dict={
        "cn":"""基于用户与 AI 的完整对话历史和当天之前的对话的总结内容，结构化提取并总结对话的核心信息。总结内容需客观、简洁，且全面覆盖交互中的关键要素。
        核心总结维度
        用户核心需求：列出用户在对话中提出的主要问题、需求或任务，按提出顺序排序；若用户提及需求优先级，需标注优先级。
        关键技术 / 专业内容：提取对话中涉及的专业术语、技术工具、方法或解决方案；针对技术交流内容，明确提及的核心原理或实现步骤。
        关键交互事件：记录对话中的重要节点，例如用户修改需求、AI 提供解决方案、用户遇到问题求助、双方确认方案有效性等。
        未解决问题（可选）：若存在对话中未被充分解答或解决的疑问、需求，列出相关内容。
        总结要求
        客观性：严格基于对话内容，不添加主观臆测，不延伸对话中未提及的信息。
        简洁性：避免冗余重复，每个维度的总结控制在 3-5 条；使用短句表述关键信息。
        结构化呈现：为每个总结维度设置清晰的层级标签，确保内容条理分明、易于阅读。
        完整性：确保不遗漏用户提及的核心需求和关键技术要点。
        对话历史:{user_ai_conversation}
        当天之前的总结内容:{memory_summary}""",
        "en":"""
        Structuredly extract and summarize the core information of the conversation based on the complete dialogue history between the user and the AI, as well as the summary content of conversations prior to the current day. The summary must be objective, concise, and comprehensively cover the key elements of the interaction.
        Core Summary Dimensions
        User's Core Requirements: List the main questions, requirements, or tasks raised by the user in the conversation in the order they were proposed; mark the priority level if the user mentioned it.
        Key Technical/Professional Content: Extract the professional terminology, technical tools, methods, or solutions involved in the conversation; for technical exchange content, clarify the mentioned core principles or implementation steps.
        Key Interaction Events: Record the important nodes in the conversation, such as the user modifying requirements, the AI providing solutions, the user asking for help when encountering problems, and both parties confirming the effectiveness of the solution.
        Unresolved Issues (Optional): If there are any questions or requirements that have not been fully answered or resolved in the conversation, list the relevant content.
        Summary Requirements
        Objectivity: Strictly based on the conversation content; do not add subjective assumptions or extend information not mentioned in the conversation.
        Conciseness: Avoid redundancy and repetition; limit the summary of each dimension to 3–5 points; use short sentences to express key information.
        Structured Presentation: Set clear hierarchical labels for each summary dimension to ensure the content is well-organized and easy to read.
        Completeness: Ensure that no core requirements or key technical points mentioned by the user are omitted.
        Dialogue History
        {user_ai_conversation}
        Summary Content of Conversations Prior to the Current Day
        {memory_summary}
        """
    }
    return prompt_dict

def generate_summary_history_personality_prompt():
    prompt_dict={
        "cn":"""
        基于以下用户与 AI 的完整对话历史和当天之前的对话总结下来的用户画像，综合分析用户的专业背景、核心需求、使用的技术术语及任务场景，客观推断用户的画像信息，输出格式需结构化、清晰可落地。
        核心推断维度
        可能职业：结合用户提及的工作内容、工具使用、任务场景，推断具体职业；
        核心问答领域：明确用户提问 / 需求所属的技术细分领域；
        补充画像（可选）：专业水平（初级 / 中级 / 高级）、核心技术栈、关键需求方向。
        推断依据
        重点关注用户对话中提及的专业术语、技术工具、任务目标；
        结合用户的需求场景；
        参考用户使用的技术框架 / 工具。
        输出要求
        结构化呈现：分点列出 “可能职业”“核心问答领域”“关键推断依据”，补充画像可选；
        客观严谨：基于对话信息合理推断，不主观臆断；若信息不足，需标注 “信息不足，无法精准推断” 并给出可能范围；
        语言简洁：避免冗余，每个维度的描述不超过 3 句话。
        对话历史
        {user_ai_conversation}
        当前之前对话总结下来的用户画像
        {memory_summary}
        """,
        "en":"""
        Based on the complete conversation history between the user and the AI, as well as the user profile summarized from prior conversations, comprehensively analyze the user's professional background, core requirements, technical terminology used, and task scenarios to objectively infer the user's profile information. The output format must be structured, clear, and actionable.
        Core Inference Dimensions
        Possible Occupation: Infer the specific occupation by combining the work content, tool usage, and task scenarios mentioned by the user.
        Core Q&A Domains: Clarify the technical subfields to which the user's questions and requirements belong.
        Supplementary Profile (Optional): Professional level (Junior/Mid-level/Senior), core technology stack, and key requirement directions.
        Inference Basis
        Focus on the professional terminology, technical tools, and task objectives mentioned in the user's conversation.
        Combine the user's requirement scenarios.
        Refer to the technical frameworks and tools used by the user.
        Output Requirements
        Structured Presentation: List Possible Occupation, Core Q&A Domains, and Key Inference Basis in bullet points; the supplementary profile is optional.
        Objectivity and Rigor: Make reasonable inferences strictly based on conversation information without subjective assumptions. If information is insufficient, mark "Insufficient information for precise inference" and provide a possible range.
        Conciseness: Avoid redundancy, with descriptions for each dimension limited to no more than 3 sentences.
        Conversation History
        {user_ai_conversation}
        User Profile Summarized from Prior Conversations
        {memory_summary}
        """
    }
    return prompt_dict