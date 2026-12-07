# 本地软件文档问答助手

用 Python 检索本地资料，再让 Qwen2.5-1.5B 在 CPU 上回答。内置 ripgrep 的中文示例资料。问最新版本时，程序查询配置仓库的 GitHub Release，并附上链接。

## 运行

在项目目录打开 PowerShell，使用 Python 3.10 或以上版本。Python 部分只用标准库。

```powershell
py -X utf8 app.py
```

输入 `怎样搜索隐藏文件？` 或 `ripgrep 最新稳定版是什么？`。输入 `/q` 退出。也可以直接传入单个问题。

```powershell
py -X utf8 app.py --inspect '退出码 2 是什么意思？'
py -X utf8 app.py --offline '如何忽略大小写？'
```

`--inspect` 显示送入模型的片段。UTF-8 编码的 Markdown、TXT 和 CSV 可放入 `docs`，每次提问都会重新读取。换一套资料时，用 `--docs` 指定目录，用 `--repo owner/repo` 指定对应的官方 GitHub 仓库。

## 在另一台 Windows x64 电脑上准备模型

1. 下载 [llama.cpp CPU 压缩包](https://github.com/ggml-org/llama.cpp/releases/download/b13041/llama-b13041-bin-win-cpu-x64.zip)，将其中的 `llama-server.exe` 和同目录的 DLL 解压到项目的 `.runtime` 目录。
2. 下载 [Qwen2.5-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/blob/main/qwen2.5-1.5b-instruct-q4_k_m.gguf)，保存为 `.models/qwen2.5-1.5b-instruct-q4_k_m.gguf`。

程序会按需启动本地推理服务，并在退出时关停。查询公开仓库的发布信息无需 API 密钥。
