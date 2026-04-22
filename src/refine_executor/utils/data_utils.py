import re
def extract_code_blocks(text: str) -> list:
    # ... regex-based code block extraction ...
    fenced = re.findall(r'```[a-zA-Z]*\n(.*?)\n```', text, re.DOTALL)
    
    # 2. 提取缩进代码块（4空格或tab）
    indent_blocks = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        # 判断是否可能是代码行（非列表、非普通句子、非注释）
        if (stripped and
            (line.startswith('    ') or line.startswith('\t')) and
            not re.match(r'^\s*[-*+]\s', line) and          # 避免列表项
            not re.match(r'^\s*\d+\.\s', line) and         # 避免有序列表
            not stripped.endswith(('.', '?', '!')) and      # 避免普通句子
            not re.match(r'^\s*//', line) and              # 避免 C++ 注释
            not re.match(r'^\s*/\*', line) and             # 避免 C 块注释
            not re.match(r'^\s*#(?!\s*include\s)', line)): # 避免误判 Python 注释（但保留 #include）
            
            block = []
            j = i
            while j < len(lines):
                current_line = lines[j]
                if (current_line.startswith('    ') or 
                    current_line.startswith('\t') or 
                    not current_line.strip()):
                    if current_line.strip():
                        block.append(current_line)
                    j += 1
                else:
                    break
            
            if len(block) >= 2:
                # 计算最小缩进
                min_indent = min(len(l) - len(l.lstrip()) for l in block if l.strip())
                clean_block = '\n'.join(
                    l[min_indent:] if len(l) >= min_indent else l 
                    for l in block
                )
                indent_blocks.append(clean_block)
            i = j
        else:
            i += 1

    candidates = fenced + indent_blocks  # 合并两种来源
    
    # 3. 过滤出真正的 C/C++/Python 代码
    real_code = []
    for block in candidates:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        
        # C/C++ 特征
        is_c_cpp = any(pat in block for pat in [
            '#include', '#define', 'int main', 'class ', 'struct ', 
            '{', '}', 'asm', '__asm__', 'extern "C"', 'template<',
            'std::', 'namespace ', 'sigaction', 'CPUID', 'xgetbv',
            'tileloadd', 'alignas', 'sigjmp_buf'
        ])
        
        # Python 特征
        is_python = any(pat in block for pat in [
            'def ', 'import ', 'from ', 'class ', 'self.', 
            'if __name__ == "__main__":', 'print(', 'with ',
            'for ', 'while ', 'try:', 'except ', 'lambda ',
            'yield ', 'async def ', 'await ', 'assert '
        ]) or (
            # 或者：多行以冒号结尾 + 缩进（Python 语法特征）
            any(l.endswith(':') for l in lines[:-1]) and
            any(l.startswith(' ') or l.startswith('\t') for l in lines[1:])
        )
        
        if is_c_cpp or is_python:
            real_code.append(block.strip())
    
    return real_code