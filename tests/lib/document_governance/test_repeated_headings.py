"""DOCUMENTATION-PROTOCOL-R268: no subheading repeats or translates its parent."""

from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# The same title in the other language, by the parent that already carries it.
TRANSLATIONS = {
    "현재 맥락과 결정 동인": ("Problem and Drivers",),
    "개발 맥락과 제약": ("Problem and Drivers",),
    "검토한 대안": ("Considered Options",),
    "검토한 기술 대안": ("Considered Options",),
    "선택된 결정과 이유": ("Chosen Option",),
    "선택과 근거": ("Chosen Option", "Rationale"),
    "긍정적·부정적 영향 및 후속 조치": ("Impacts",),
    "운영 영향 및 이관 대상": ("Impacts",),
    "설계 대상과 제품 경계": ("System Boundary",),
    "컴포넌트 및 데이터 흐름": ("Structure",),
    "지속 운영 문서 승격 계획": ("Evolution",),
    "이해관계자와 관심사": ("Purpose and Readers",),
    "제어 평면 및 시스템 경계": ("Context",),
    "규범 규칙 표": ("Rules",),
    "로컬 용어 표": ("Rules", "Local Terms"),
    "품질 속성과 위험 등급": ("Rules",),
    "실패 처리 및 예외 기준": ("Exceptions",),
    "정기 점검 및 분석 절차": ("Procedure",),
    "Steps": ("사용 절차", "복구 단계", "진단과 복구 단계"),
    "Environment": ("사전 조건",),
}


def repeated_headings(text: str) -> list[str]:
    """Return each H3 or deeper heading that repeats or translates an ancestor."""
    path: list[tuple[int, str]] = []
    fence = None
    found = []
    for line in text.splitlines():
        if marker := re.match(r"\s*(```|~~~)", line):
            if fence is None:
                fence = marker[1]
            elif fence == marker[1]:
                fence = None
            continue
        heading = re.match(r"(#{1,6}) (.+?)\s*$", line)
        if fence or heading is None:
            continue
        level, title = len(heading[1]), heading[2]
        while path and path[-1][0] >= level:
            path.pop()
        sections = [name for depth, name in path if depth >= 2]
        parent = sections[-1] if sections else ""
        # The shared contract names some sections with a parenthesized gloss.
        plain = re.sub(r" ?\(.*\)$", "", parent)
        if title in sections or title in TRANSLATIONS.get(plain, ()):
            found.append(f"{parent} > {title}")
        path.append((level, title))
    return found


class RepeatedHeadingTests(unittest.TestCase):
    def test_repeated_and_translated_subheadings_are_found(self) -> None:
        self.assertEqual(
            ["Usage > Usage", "Start > Usage", "규범 규칙 표 (Rule ID) > Rules"],
            repeated_headings(
                "# T\n## Usage\n### Usage\n### Start\n#### Usage\n"
                "```\n#### Usage\n```\n## 규범 규칙 표 (Rule ID)\n### Rules\n"
                "## Rules\n### Enforcement\n"
            ),
        )

    def test_tracked_markdown_has_none(self) -> None:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--", "*.md"],
            cwd=ROOT,
            capture_output=True,
            check=True,
            text=True,
        ).stdout
        for name in filter(None, listed.split("\0")):
            path = ROOT / name
            if path.is_file():
                with self.subTest(path=name):
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual([], repeated_headings(text))


if __name__ == "__main__":
    unittest.main()
