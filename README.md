# Python Study Pack · 复习资料整理工具

[English documentation](README.en.md) · MIT License · Python 3.10+

把零散的 Markdown / TXT 复习笔记整理成一份可打印、自测和导入闪卡软件的复习包。适合学习 Python、数据结构或其他课程，不需要 API Key，也不会上传笔记。

**这是一个初始版本（v0.1.0）**：工具会保留输入的知识点，并提取明确写好的问答，不会凭空生成或自动验证课程答案。

## 快速开始

下载仓库 ZIP 或克隆后，进入项目目录。Windows 可以用 `py` 替代 `python`，macOS/Linux 可以用 `python3`。

```sh
python study_pack.py check examples
python study_pack.py build examples --out my-study-pack --seed 42
```

运行后，在 `my-study-pack/` 目录获得：

| 文件 | 用途 |
| --- | --- |
| `review.md` | 合并的复习笔记，保留来源 |
| `quiz.md` | 打乱顺序的自测题，不显示答案 |
| `answers.md` | 与自测题一一对应的参考答案 |
| `flashcards.csv` | 可导入闪卡工具的问答、主题与来源 |
| `index.json` | 可供其他程序使用的结构化索引 |

打开 Markdown 文件即可阅读、复制或使用 Markdown 编辑器打印。CSV 为 UTF-8，可导入 Anki 等工具；导入时映射 question、answer 字段，跳过标题行。

## 编写自己的笔记

创建一个 `notes/` 文件夹，把 UTF-8 编码的 .md / .txt 文件放进去：

```md
# Python 基础
## 循环
循环用于重复执行操作。

问：range(1, 5) 会生成哪些整数？
答：1、2、3、4。

Q: What is a dictionary?
A: A collection mapping keys to values.
```

支持中文和英文问答标记、分级 Markdown 标题、多行答案和 Markdown 代码块。用新标题或下一个问答开始新的内容。引用来源含相对文件名、行号和主题。

```sh
python study_pack.py check notes
python study_pack.py build notes --out pack --seed 2026
```

- 不指定 `--seed` 会保留文件和题目的原有顺序；同一随机种子会生成相同顺序。
- `check` 会检查重复题目、缺少答案、孤立答案标记和 UTF-8 编码。
- 默认不会覆盖已生成的文件。如确实要更新，使用 `--force`，只替换固定的五个输出文件。
- 输出目录请放在输入笔记目录外。隐藏文件、符号链接不会被递归导入。
- 只有普通笔记、没有问答时，也可生成合并笔记；自测及答案会提示暂时无题。

## 安装和测试

仅使用 Python 标准库，不需要安装第三方运行依赖。

```sh
python study_pack.py --help
python -m unittest discover -s tests -v
```

仓库示例是原创的小型练习，不包含真实个人笔记、学校作业、考试试卷或个人信息。工具本地运行且不发送网络请求；生成的答案、索引及 CSV 可能含你的原始笔记，请谨慎分享。内容正确性仍由使用者核实。不要将来源不可信的 CSV 直接作为电子表格运行。

## 后续发展

欢迎用你自己的笔记测试并提出问题，例如：
- 添加更灵活的题型、难度标签和复习计划；
- 改善 Markdown 兼容性和闪卡导出；
- 增加 PDF / 文档导入（需要合适的解析依赖）。

提交改动前，请先运行测试，并提供不含私人信息的最小复现示例。见 [贡献指南](CONTRIBUTING.md)。

本项目不是 AI 答题器，也不连接或操作学校考试平台。
