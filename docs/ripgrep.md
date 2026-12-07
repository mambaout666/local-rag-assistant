# ripgrep 搜索入门

## 搜索目录

在当前目录及其子目录搜索 TODO，可以运行 `rg "TODO" .`。最后的点代表当前目录。

## 行号

用 `-n`（`--line-number`）显示匹配行的行号。例如 `rg -n "TODO" .`。

## 忽略大小写

用 `-i`（`--ignore-case`）忽略大小写。例如 `rg -i "error" .` 可以匹配 ERROR 和 error。

## 固定字符串

用 `-F`（`--fixed-strings`）按字面匹配固定字符串。比如 `rg -F "a.b" .` 只匹配包含 a.b 的行，点号按普通字符处理。

## 文件类型和文件名筛选

用 `-t py` 只搜索 Python 文件，例如 `rg -t py "import" .`。用 `rg --type-list` 查看支持的文件类型。

用 `-g "*.md"` 只搜索 Markdown 文件。例如 `rg -g "*.md" "配置" .`。这个参数匹配文件名，搜索词仍然匹配文件内容。

## 隐藏文件和忽略规则

ripgrep 默认跳过隐藏文件和被忽略规则排除的文件。用 `--hidden` 搜索隐藏文件，仍然遵守项目里的忽略规则。

用 `--no-ignore` 关闭忽略规则。若要同时搜索隐藏文件和被忽略的文件，可以组合 `--hidden --no-ignore`。

## 上下文和输出

用 `-C 2` 显示匹配行前后各两行。只看前两行用 `-B 2`，只看后两行用 `-A 2`。

用 `-l`（`--files-with-matches`）只列出有匹配的文件名。例如 `rg -l "TODO" .`。

资料整理自 [ripgrep 用户指南](https://github.com/BurntSushi/ripgrep/blob/master/GUIDE.md)。
