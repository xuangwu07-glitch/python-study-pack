# Python Study Pack

[简体中文](README.md) · MIT License · Python 3.10+

A tiny offline utility that turns UTF-8 Markdown and text notes into a combined review guide, a question-only quiz, a matching answer key, flashcard CSV, and a JSON index. It preserves source references and extracts explicit Q/A pairs; it does not generate or fact-check answers.

## Quick start

Download or clone the repository, then run:

```sh
python study_pack.py check examples
python study_pack.py build examples --out my-study-pack --seed 42
python -m unittest discover -s tests -v
```

On Windows, `py` also works; use `python3` where needed on other systems. No third-party runtime dependencies.

Create your own notes with headings and markers:

```md
# Python
## Lists

Q: Are lists mutable?
A: Yes.

问：元组可变吗？
答：不可变。
```

The tool accepts a file or directory, recursively reads .md/.txt notes, and reports duplicate or malformed question-answer pairs before writing anything. Multi-line answers and fenced code are supported.

```sh
python study_pack.py build notes --out pack
```

Optional `--seed` shuffles quiz/answer/CSV ordering consistently. Output must be outside the input directory. Existing generated files are protected unless `--force` is supplied.

| Output | Purpose |
|---|---|
| review.md | Consolidated notes |
| quiz.md | Practice without answer text |
| answers.md | Matching answer key |
| flashcards.csv | UTF-8 question/answer/topic/source records |
| index.json | Machine-readable sources and cards |

The initial version is deliberately small. See [CONTRIBUTING.md](CONTRIBUTING.md) for contributions. All example data is synthetic. The program does not send notes to a server, but exported packs still contain local note content; review before sharing. It does not access learning platforms or automate exams.
