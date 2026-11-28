#!/usr/bin/env python3
"""모든 overview.md의 summary·tags를 모아 루트 CATALOG.md를 생성한다.

사용:
  python3 scripts/build_catalog.py          # CATALOG.md 생성/갱신
  python3 scripts/build_catalog.py --check  # 최신 여부만 확인 (다르면 종료 코드 1)
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "CATALOG.md"
SKIP_DIRS = {"repos", "artifacts", "scripts", "templates", "wiki", "deepwiki-ko"}


def parse_frontmatter(path: Path) -> dict:
    """overview.md 상단 YAML frontmatter에서 summary·tags·sha를 파싱한다."""
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return {}
    fm: dict = {}
    lines = m.group(1).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        k, sep, v = line.partition(":")
        if sep and not line.startswith((" ", "-", "\t")):
            key = k.strip()
            val = v.strip()
            if key == "tags":
                if val.startswith("[") and val.endswith("]"):
                    inner = val[1:-1].strip()
                    fm["tags"] = [t.strip().strip('"').strip("'") for t in inner.split(",") if t.strip()]
                elif not val:
                    tags = []
                    while i + 1 < len(lines) and lines[i + 1].lstrip().startswith("- "):
                        i += 1
                        tags.append(lines[i].lstrip()[2:].strip().strip('"').strip("'"))
                    fm["tags"] = tags
                else:
                    fm["tags"] = [val.strip('"').strip("'")]
            else:
                fm[key] = val.strip('"').strip("'")
        i += 1
    return fm


def iter_overviews():
    """(topic, overview_path) 목록을 (topic.lower(), repo.lower()) 순으로 반환한다."""
    found = []
    for ov in (ROOT / "reports").glob("*/overview.md"):
        found.append(("", ov))
    for d in ROOT.iterdir():
        if not d.is_dir() or d.name.startswith(".") or d.name in SKIP_DIRS:
            continue
        if (d / "reports").is_dir():
            for ov in (d / "reports").glob("*/overview.md"):
                found.append((d.name, ov))
    found.sort(key=lambda item: (item[0].lower(), item[1].parent.name.lower()))
    return found


def generate_catalog_text() -> str:
    """CATALOG.md 전체 문자열을 생성한다."""
    entries = iter_overviews()
    lines = [
        "# Catalog",
        "",
        "> 자동 생성 파일(수동 편집 금지). 갱신: `python3 scripts/build_catalog.py`",
        f"> 등록 레포: {len(entries)}개",
        "",
        "| 레포 | 주제 | 한 줄 요약 | 태그 | 입구 | 스펙 |",
        "|---|---|---|---|---|---|",
    ]
    for topic, ov in entries:
        repo = ov.parent.name
        fm = parse_frontmatter(ov)
        summary = str(fm.get("summary", "")).replace("|", "\\|").strip() or "—"
        tags = fm.get("tags", [])
        tags_str = ", ".join(f"`{t}`" for t in tags) if tags else "—"
        rel = ov.relative_to(ROOT).as_posix()
        topic_str = f"`{topic}/`" if topic else "—"
        caps_dir = ov.parent / "capabilities"
        cap_count = len(list(caps_dir.glob("*.md"))) if caps_dir.is_dir() else 0
        spec_str = f"{cap_count}개" if cap_count else "—"
        lines.append(f"| {repo} | {topic_str} | {summary} | {tags_str} | [overview]({rel}) | {spec_str} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build or verify CATALOG.md")
    parser.add_argument("--check", action="store_true", help="CATALOG.md 최신 여부만 확인")
    args = parser.parse_args()

    expected = generate_catalog_text()
    if args.check:
        if not CATALOG_PATH.is_file():
            print("CATALOG.md 없음 (python3 scripts/build_catalog.py 실행 필요)")
            return 1
        current = CATALOG_PATH.read_text(encoding="utf-8", errors="replace")
        if current != expected:
            print("CATALOG.md가 최신이 아님 (python3 scripts/build_catalog.py 실행 필요)")
            return 1
        print("CATALOG.md OK")
        return 0

    CATALOG_PATH.write_text(expected, encoding="utf-8")
    print(f"Wrote {CATALOG_PATH.relative_to(ROOT)} ({len(iter_overviews())} repos)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
