import csv
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Passage:
    text: str
    source: str


def split_text(text: str, name: str):
    # 以空行为段落边界。长段落留一点重叠，减少命令和说明被切开的机会。
    text = re.sub(r"^[ \t]+$", "", text, flags=re.MULTILINE)
    heading = ""
    for paragraph in re.finditer(r"[^\n]+(?:\n[^\n]+)*", text):
        body = paragraph.group()
        if name.lower().endswith(".md") and re.fullmatch(r"#{1,6} [^\n]+", body):
            heading = body + "\n"
            continue
        first_line = text.count("\n", 0, paragraph.start()) + 1
        for start in range(0, len(body), 580):
            line = first_line + body.count("\n", 0, start)
            yield Passage(heading + body[start:start + 640].strip(), f"{name}:{line}")
            if start + 640 >= len(body):
                break


def read_csv(path: Path, name: str):
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        headers = next(rows, [])
        for row in rows:
            fields = []
            for index, value in enumerate(row):
                if value.strip():
                    label = headers[index] if index < len(headers) else f"第 {index + 1} 列"
                    fields.append(f"{label}={value.strip()}")
            if fields:
                yield Passage("；".join(fields)[:640], f"{name}:{rows.line_num}")


def load_passages(folder: Path) -> list[Passage]:
    passages = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(folder).as_posix()
        suffix = path.suffix.lower()
        if suffix in {".md", ".txt"}:
            passages.extend(split_text(path.read_text(encoding="utf-8-sig"), name))
        elif suffix == ".csv":
            passages.extend(read_csv(path, name))
    return passages


def terms(text: str) -> set[str]:
    tokens = set()
    for word in re.findall(r"--?[A-Za-z][A-Za-z0-9-]*|[A-Za-z0-9]+|[\u3400-\u9fff]+", text):
        if word.startswith("-"):
            tokens.add(word)
        elif word.isascii():
            tokens.add(word.lower())
        else:
            # 中文用相邻两个字匹配，英文单词和命令参数保留完整。
            tokens.update(word[i:i + 2] for i in range(len(word) - 1))
    return tokens


def retrieve(question: str, passages: list[Passage], limit: int) -> list[Passage]:
    query = terms(question)
    matches = [(passage, query & terms(passage.text)) for passage in passages]
    frequency = Counter(term for _, words in matches for term in words)
    # 同时匹配多个关键词的片段得分更高，出现在较少段落里的词权重更大。
    weights = {term: 1 + math.log((len(passages) + 1) / (count + 1))
               for term, count in frequency.items()}
    scored = []
    for passage, words in matches:
        # 避免长问题只碰巧重合一个中文双字词，就被送去作答。
        if not words or (len(query) > 1 and len(words) == 1 and not next(iter(words)).isascii()):
            continue
        score = sum(weights[term] for term in sorted(words))
        scored.append((score, passage))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [passage for _, passage in scored[:limit]]
