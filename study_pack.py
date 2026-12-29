"""Turn local Markdown/text notes into a printable study pack."""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

VERSION = "0.1.0"
SUFFIXES = {".md", ".txt"}
QUESTION = re.compile(r"^\s*(?:Q|问|问题)\s*[:：]\s*(.*)$", re.IGNORECASE)
ANSWER = re.compile(r"^\s*(?:A|答|答案)\s*[:：]\s*(.*)$", re.IGNORECASE)
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
OUTPUTS = ("review.md", "quiz.md", "answers.md", "flashcards.csv", "index.json")


@dataclass
class Card:
    question: str
    answer: str
    source: str
    line: int
    topic: str


@dataclass
class Note:
    source: str
    content: str


def parse_note(source: str, content: str) -> tuple[list[Card], list[str]]:
    """Extract explicit Q/A pairs, never interpret code-fence contents as markers."""
    cards: list[Card] = []
    issues: list[str] = []
    headings: list[tuple[int, str]] = []
    question: str | None = None
    start = 0
    answer: list[str] | None = None
    topic = ""
    fence: str | None = None

    def finish() -> None:
        nonlocal question, answer
        if question is not None:
            body = "\n".join(answer or []).strip()
            if not question.strip():
                issues.append(f"{source}:{start}: empty question / 问题为空")
            elif not body:
                issues.append(f"{source}:{start}: missing answer / 缺少答案")
            else:
                cards.append(Card(question.strip(), body, source, start, topic))
        question = None
        answer = None

    for n, line in enumerate(content.splitlines(), 1):
        marker = FENCE.match(line)
        if fence is not None:
            if answer is not None:
                answer.append(line)
            if marker and marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence) and not marker.group(2).strip():
                fence = None
            continue
        if marker:
            if answer is not None:
                answer.append(line)
            fence = marker.group(1)
            continue
        heading = HEADING.match(line)
        if heading:
            finish()
            level = len(heading.group(1))
            headings = [(l, t) for l, t in headings if l < level]
            headings.append((level, heading.group(2)))
            continue
        q = QUESTION.match(line)
        if q:
            finish()
            question = q.group(1)
            start = n
            topic = " / ".join(t for _, t in headings)
            continue
        a = ANSWER.match(line)
        if a:
            if question is None:
                issues.append(f"{source}:{n}: answer without question / 没有对应问题")
            elif answer is not None:
                issues.append(f"{source}:{n}: repeated answer marker / 重复答案标记")
                answer.append(a.group(1))
            else:
                answer = [a.group(1)]
            continue
        if question is not None:
            if answer is not None:
                answer.append(line)
            elif line.strip():
                # Allow a question to continue over multiple lines before A:.
                question += "\n" + line
    finish()
    return cards, issues


def read_notes(root: Path) -> tuple[list[Note], list[Card], list[str]]:
    if root.is_symlink():
        raise ValueError("Symbolic-link inputs are not supported.")
    if root.is_file():
        if root.suffix.lower() not in SUFFIXES:
            raise ValueError("Input must be a .md or .txt file, or a folder.")
        paths = [(root.name, root)]
    elif root.is_dir():
        paths = []
        for p in root.rglob("*"):
            rel = p.relative_to(root)
            if any(part.startswith(".") for part in rel.parts):
                continue
            if p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent != root and root in parent.parents):
                continue
            if p.is_file() and p.suffix.lower() in SUFFIXES:
                paths.append((rel.as_posix(), p))
        paths.sort(key=lambda pair: pair[0])
    else:
        raise ValueError(f"Input not found: {root}")
    if not paths:
        raise ValueError("No Markdown/text notes found.")
    notes: list[Note] = []
    cards: list[Card] = []
    issues: list[str] = []
    seen: dict[str, Card] = {}
    for label, path in paths:
        try:
            content = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            issues.append(f"{label}: not UTF-8 / 请使用 UTF-8 编码")
            continue
        notes.append(Note(label, content))
        parsed, errors = parse_note(label, content)
        issues.extend(errors)
        for card in parsed:
            key = " ".join(card.question.casefold().split())
            if key in seen:
                first = seen[key]
                issues.append(f"{label}:{card.line}: duplicate question / 重复问题 ({first.source}:{first.line})")
            else:
                seen[key] = card
                cards.append(card)
    return notes, cards, issues


def source_label(card: Card) -> str:
    return f"{card.source}:{card.line}" + (f" · {card.topic}" if card.topic else "")


def render(notes: list[Note], cards: list[Card], seed: int | None = None) -> dict[str, str]:
    ordered = list(cards)
    if seed is not None:
        random.Random(seed).shuffle(ordered)
    review = ["# 复习笔记 / Review notes", ""]
    for note in notes:
        review += [f"## 来源 / Source: {note.source}", "", note.content.rstrip(), "", "---", ""]
    quiz = ["# 自测题 / Practice quiz", "", "先独立作答，再查看 answers.md。", ""]
    answers = ["# 参考答案 / Answer key", ""]
    if not ordered:
        quiz += ["没有显式 Q/A 卡片 / No explicit Q/A cards found.", ""]
        answers += ["没有显式 Q/A 卡片 / No explicit Q/A cards found.", ""]
    for i, card in enumerate(ordered, 1):
        quiz += [f"## {i}. {card.question}", "", f"来源 / Source: {source_label(card)}", "", "作答 / Answer: ____________________", ""]
        answers += [f"## {i}. {card.question}", "", card.answer, "", f"来源 / Source: {source_label(card)}", ""]
    stream = io.StringIO(newline="")
    csv_writer = csv.writer(stream)
    csv_writer.writerow(["question", "answer", "topic", "source"])
    for card in ordered:
        csv_writer.writerow([card.question, card.answer, card.topic, source_label(card)])
    index = {
        "format_version": 1,
        "note_count": len(notes),
        "card_count": len(ordered),
        "seed": seed,
        "sources": [note.source for note in notes],
        "cards": [{"number": i, **asdict(card)} for i, card in enumerate(ordered, 1)],
    }
    return {
        "review.md": "\n".join(review).rstrip() + "\n",
        "quiz.md": "\n".join(quiz).rstrip() + "\n",
        "answers.md": "\n".join(answers).rstrip() + "\n",
        "flashcards.csv": stream.getvalue(),
        "index.json": json.dumps(index, ensure_ascii=False, indent=2) + "\n",
    }


def write_pack(root: Path, output: Path, files: dict[str, str], force: bool) -> None:
    resolved_out = output.resolve()
    resolved_root = root.resolve()
    if root.is_dir() and (resolved_out == resolved_root or resolved_root in resolved_out.parents):
        raise ValueError("Output must be outside the input folder to avoid re-importing generated files.")
    targets = [output / name for name in OUTPUTS]
    if any(p.resolve() == resolved_root for p in targets):
        raise ValueError("Refusing to overwrite the input note.")
    collisions = [p.name for p in targets if p.exists() or p.is_symlink()]
    if collisions and not force:
        raise ValueError("Output already exists: " + ", ".join(collisions) + ". Use --force to replace generated files.")
    if any(p.is_symlink() or (p.exists() and not p.is_file()) for p in targets):
        raise ValueError("Refusing to write through symbolic links or replace non-file outputs.")
    output.mkdir(parents=True, exist_ok=True)
    for name in OUTPUTS:
        (output / name).write_text(files[name], encoding="utf-8", newline="")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build local study notes, quizzes and flashcards.")
    parser.add_argument("--version", action="version", version=VERSION)
    subs = parser.add_subparsers(dest="command", required=True)
    check = subs.add_parser("check", help="Validate note Q/A pairs.")
    check.add_argument("input", type=Path)
    build = subs.add_parser("build", help="Generate a study pack.")
    build.add_argument("input", type=Path)
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--seed", type=int, help="Shuffle questions reproducibly.")
    build.add_argument("--force", action="store_true", help="Replace the five generated files.")
    args = parser.parse_args(argv)
    try:
        notes, cards, issues = read_notes(args.input)
        if issues:
            for issue in issues:
                print(issue, file=sys.stderr)
            return 1
        if args.command == "build":
            write_pack(args.input, args.out, render(notes, cards, args.seed), args.force)
            print(f"Created {len(OUTPUTS)} files in {args.out}")
        print(f"{len(notes)} notes, {len(cards)} cards / {len(notes)} 份笔记，{len(cards)} 道题")
        return 0
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
