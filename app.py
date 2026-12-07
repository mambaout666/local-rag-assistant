import argparse
import gzip
import json
import re
import sys
from pathlib import Path
from contextlib import ExitStack
from http.client import HTTPException
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from model import NO_ANSWER, ROOT, generate, start_model
from retrieval import Passage, load_passages, retrieve


LATEST = re.compile(
    r"最新|当前(?:稳定)?版本|现在版本|目前版本|最近(?:一版|更新|发布|版本)"
    r"|今天(?:更新|发布)|\blatest\b|\bcurrent version\b",
    re.IGNORECASE,
)


RELEASE_NOTES = re.compile(
    r"变化|新功能|更新(?:内容|日志|了什么)|发布说明|改了什么|changelog|release notes",
    re.IGNORECASE,
)


def fetch_release(repo: str) -> dict:
    request = Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={
            "Accept": "application/vnd.github+json",
            "Accept-Encoding": "gzip",
            "User-Agent": "local-rag-assistant",
        },
    )
    # 网络连接偶尔会断开，重试一次。HTTP 状态错误直接交给调用方。
    for attempt in range(2):
        try:
            with urlopen(request, timeout=12) as response:
                data = response.read()
                if response.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
            return json.loads(data)
        except HTTPError:
            raise
        except (OSError, HTTPException, EOFError):
            if attempt == 1:
                raise


def latest_release(repo: str, question: str) -> Passage:
    release = fetch_release(repo)
    text = (
        f"{repo} 最新稳定版为 {release['tag_name']}。\n"
        f"发布日期（UTC）为 {release['published_at'][:10]}。"
    )
    if RELEASE_NOTES.search(question):
        notes = (release.get("body") or "").replace("\r\n", "\n").strip()
        if notes:
            text += f"\n发布说明节选\n{notes[:1800]}"
    return Passage(text, release["html_url"])


def questions(first: str | None):
    if first is not None:
        yield first.strip()
        return
    print("软件文档助手。输入问题，或输入 /q 退出。")
    while True:
        try:
            question = input("\n你 > ").strip()
        except EOFError:
            return
        if question == "/q":
            return
        yield question


def main() -> int:
    parser = argparse.ArgumentParser(description="用本地 Qwen 回答软件文档问题")
    parser.add_argument("question", nargs="?", help="省略时进入交互模式")
    parser.add_argument("--docs", type=Path, default=ROOT / "docs", help="本地资料目录")
    parser.add_argument("--repo", default="BurntSushi/ripgrep", help="官方 GitHub 仓库 owner/repo")
    parser.add_argument("--offline", action="store_true", help="仅使用本地资料")
    parser.add_argument("--top-k", type=int, choices=range(1, 6), default=3, help="最多使用几个本地片段")
    parser.add_argument("--inspect", action="store_true", help="显示检索片段与耗时")
    args = parser.parse_args()
    if not args.docs.is_dir():
        parser.error(f"资料目录不存在（{args.docs}）")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", args.repo):
        parser.error("--repo 应写成 owner/repo")

    model_url = None
    exit_code = 0
    with ExitStack() as resources:
        for question in questions(args.question):
            if not question:
                continue
            started = perf_counter()
            try:
                if LATEST.search(question):
                    if args.offline:
                        print("离线模式下无法核实最新版本。")
                        continue
                    try:
                        passages = [latest_release(args.repo, question)]
                    except (OSError, ValueError, KeyError, HTTPException, EOFError) as error:
                        print(f"官方发布页查询失败（{error}）。", file=sys.stderr)
                        exit_code = 1
                        continue
                else:
                    passages = retrieve(question, load_passages(args.docs), args.top_k)

                if args.inspect:
                    print(f"检索耗时 {perf_counter() - started:.3f} 秒")
                    for i, passage in enumerate(passages, 1):
                        print(f"\n[{i}] {passage.source}\n{passage.text}")
                if not passages:
                    print(NO_ANSWER)
                    continue

                if model_url is None:
                    print("正在启动本地 Qwen…", file=sys.stderr)
                    model_url = resources.enter_context(start_model())
                started = perf_counter()
                answer = generate(model_url, question, passages)
                if answer == NO_ANSWER and len(passages) > 1:
                    # 小模型有时会被无关片段干扰，保留首选依据重试一次。
                    if args.inspect:
                        print("模型尝试只用首条检索结果。")
                    answer = generate(model_url, question, passages[:1])
                print(f"\n{answer}")
                print("\n检索来源")
                for i, passage in enumerate(passages, 1):
                    print(f"[{i}] {passage.source}")
                if args.inspect:
                    print(f"生成耗时 {perf_counter() - started:.3f} 秒")
            except (OSError, ValueError, KeyError, HTTPException, RuntimeError) as error:
                print(f"处理失败（{error}）。", file=sys.stderr)
                exit_code = 1
    return exit_code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
