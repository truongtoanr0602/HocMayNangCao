"""Conservative Vietnamese question splitting. No retrieval labels are inputs."""
import re

_SPLIT = re.compile(
    r"\s*(?:[?;]+|\n+|(?:,\s*|\s+(?:và|còn|đồng thời)\s+)"
    r"(?=[^,;?]{0,48}\b(?:bao nhiêu|thế nào|như thế nào|được không|không\b|khi nào|"
    r"là gì|có phải|tính sao|ra sao|bằng cách nào|cần gì|từ đâu|ai\b)))\s*", re.I)
_QUESTION = re.compile(r"bao nhiêu|thế nào|không\b|khi nào|là gì|được mấy|ra sao|bao lâu|có phải|được gì", re.I)


def extract_issues(question):
    text = question.strip()
    if not text:
        raise ValueError("Empty question")
    parts = []
    for part in _SPLIT.split(text):
        part = part.strip(" ,.?")
        if not part:
            continue
        if parts and not _QUESTION.search(parts[-1]):
            parts[-1] += ", " + part
        else:
            parts.append(part)
    if not parts:
        raise ValueError("Empty question")
    return [{"issue_id": f"I{i}", "text": part, "facts": text} for i, part in enumerate(parts, 1)]
