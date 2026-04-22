import re

def clean_url(url: str) -> str:
    illegal_suffix_chars = ',)!;:]}\\\'"'
    last_valid_index = len(url)
    for i in range(len(url) - 1, -1, -1):
        if url[i] not in illegal_suffix_chars:
            last_valid_index = i + 1
            break
    cleaned_url = url[:last_valid_index]
    return cleaned_url if cleaned_url.startswith(("http://", "https://")) else None

def extract_urls(text: str) -> list:
    url_pattern = r'https?://[a-zA-Z0-9\-._~:/?#\[\]@!$&\'()*+,;=]+?(?=[^\w\-._~:/?#\[\]@!$&\'()*+,;=]|$)'
    preliminary_urls = re.findall(url_pattern, text)
    temp_urls = []
    for url in preliminary_urls:
        parts = url.split('http')
        if len(parts) > 2:
            for part in parts[1:]:
                if part:
                    temp_urls.append("http" + part)
        else:
            temp_urls.append(url)
    final_urls = []
    for url in temp_urls:
        cleaned = clean_url(url)
        if cleaned:
            final_urls.append(cleaned)
    return list(dict.fromkeys(final_urls))  # 去重保序

def is_github_code_url(url: str) -> bool:
    patterns = [
        r'^https?://github\.com/[\w.-]+/[\w.-]+/?$',
        r'^https?://github\.com/[\w.-]+/[\w.-]+/blob/[\w.-]+/.*$',
        r'^https?://github\.com/[\w.-]+/[\w.-]+/tree/[\w.-]+/.*$',
        r'^https?://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/[\w.-]+/.*$'
    ]
    return any(re.match(p, url) for p in patterns)