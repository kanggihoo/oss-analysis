#!/usr/bin/env python3
"""oss-analysis 분석 문서(reports/, GUIDE.md) 대상 SQLite FTS5 + 한글 부분일치 검색 CLI.

사용:
  python3 scripts/search.py "가계부"
  python3 scripts/search.py "checkpoint resume" --type capability
  python3 scripts/search.py "프록시" --limit 10 --json
"""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / ".cache" / "search.sqlite"
SKIP_DIRS = {"repos", "artifacts", "scripts", "templates", "wiki", "deepwiki-ko"}
HANGUL_RE = re.compile(r"[\uac00-\ud7a3]")


def parse_doc(path: Path, topic: str, repo: str, doc_type: str) -> dict:
    """마크다운 문서에서 frontmatter(summary, tags), 제목, 본문을 추출한다."""
    text = path.read_text(encoding="utf-8", errors="replace")
    summary = ""
    tags_str = ""
    body = text

    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if m:
        body = text[m.end():]
        fm_lines = m.group(1).splitlines()
        i = 0
        while i < len(fm_lines):
            line = fm_lines[i]
            k, sep, v = line.partition(":")
            if sep and not line.startswith((" ", "-", "\t")):
                key = k.strip()
                val = v.strip()
                if key == "summary":
                    summary = val.strip('"').strip("'")
                elif key == "tags":
                    if val.startswith("[") and val.endswith("]"):
                        tags = [t.strip().strip('"').strip("'") for t in val[1:-1].split(",") if t.strip()]
                        tags_str = " ".join(tags)
                    elif not val:
                        tags = []
                        while i + 1 < len(fm_lines) and fm_lines[i + 1].lstrip().startswith("- "):
                            i += 1
                            tags.append(fm_lines[i].lstrip()[2:].strip().strip('"').strip("'"))
                        tags_str = " ".join(tags)
                    else:
                        tags_str = val.strip('"').strip("'")
            i += 1

    title = ""
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("# "):
            title = s[2:].strip()
            break

    return {
        "path": path.relative_to(ROOT).as_posix(),
        "repo": repo,
        "topic": topic,
        "doc_type": doc_type,
        "tags": tags_str,
        "summary": summary,
        "title": title,
        "body": body,
    }


def iter_target_files():
    """색인 대상 문서 (path, topic, repo, doc_type) 목록을 반환한다."""
    targets = []

    def add_report_dir(topic: str, reports_dir: Path):
        if not reports_dir.is_dir():
            return
        for repo_dir in sorted(reports_dir.iterdir()):
            if not repo_dir.is_dir():
                continue
            repo = repo_dir.name
            ov = repo_dir / "overview.md"
            if ov.is_file():
                targets.append((ov, topic, repo, "overview"))
            for cap in sorted((repo_dir / "capabilities").glob("*.md")):
                targets.append((cap, topic, repo, "capability"))
            for q in sorted((repo_dir / "questions").glob("*.md")):
                targets.append((q, topic, repo, "question"))

    add_report_dir("", ROOT / "reports")
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith(".") or d.name in SKIP_DIRS:
            continue
        if (d / "reports").is_dir():
            add_report_dir(d.name, d / "reports")
            guide = d / "GUIDE.md"
            if guide.is_file():
                targets.append((guide, d.name, d.name, "guide"))

    return targets


def ensure_schema(conn: sqlite3.Connection, rebuild: bool = False):
    if rebuild:
        conn.executescript(
            """
            DROP TABLE IF EXISTS meta_files;
            DROP TABLE IF EXISTS docs_meta;
            DROP TABLE IF EXISTS docs_fts;
            """
        )
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta_files (
            path TEXT PRIMARY KEY,
            mtime_ns INTEGER NOT NULL,
            size INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS docs_meta (
            path TEXT PRIMARY KEY,
            repo TEXT NOT NULL,
            topic TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            tags TEXT NOT NULL,
            summary TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(
            path UNINDEXED,
            repo,
            topic,
            doc_type UNINDEXED,
            tags,
            summary,
            title,
            body,
            tokenize='unicode61'
        );
        """
    )


def sync_index(conn: sqlite3.Connection):
    existing = {row[0]: (row[1], row[2]) for row in conn.execute("SELECT path, mtime_ns, size FROM meta_files")}
    targets = iter_target_files()
    current_paths = set()

    for path, topic, repo, doc_type in targets:
        rel = path.relative_to(ROOT).as_posix()
        current_paths.add(rel)
        st = path.stat()
        sig = (st.st_mtime_ns, st.st_size)
        if existing.get(rel) == sig:
            continue
        doc = parse_doc(path, topic, repo, doc_type)
        conn.execute("DELETE FROM docs_meta WHERE path = ?", (rel,))
        conn.execute("DELETE FROM docs_fts WHERE path = ?", (rel,))
        conn.execute(
            "INSERT INTO docs_meta (path, repo, topic, doc_type, tags, summary, title, body) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (doc["path"], doc["repo"], doc["topic"], doc["doc_type"], doc["tags"], doc["summary"], doc["title"], doc["body"]),
        )
        conn.execute(
            "INSERT INTO docs_fts (path, repo, topic, doc_type, tags, summary, title, body) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (doc["path"], doc["repo"], doc["topic"], doc["doc_type"], doc["tags"], doc["summary"], doc["title"], doc["body"]),
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta_files (path, mtime_ns, size) VALUES (?, ?, ?)",
            (rel, sig[0], sig[1]),
        )

    removed = set(existing.keys()) - current_paths
    for rel in removed:
        conn.execute("DELETE FROM docs_meta WHERE path = ?", (rel,))
        conn.execute("DELETE FROM docs_fts WHERE path = ?", (rel,))
        conn.execute("DELETE FROM meta_files WHERE path = ?", (rel,))

    conn.commit()


def make_snippet(text: str, tokens: list[str], width: int = 120) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return ""
    lower = clean.lower()
    pos = -1
    for tok in tokens:
        idx = lower.find(tok.lower())
        if idx != -1:
            pos = idx
            break
    if pos == -1:
        return clean[:width] + ("..." if len(clean) > width else "")
    start = max(0, pos - width // 3)
    end = min(len(clean), start + width)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(clean) else ""
    return prefix + clean[start:end] + suffix


def fts_query(tokens: list[str]) -> str:
    escaped = []
    for t in tokens:
        t_clean = t.replace('"', '""')
        escaped.append(f'"{t_clean}"*')
    return " AND ".join(escaped)


def search_docs(conn: sqlite3.Connection, query: str, doc_type: str | None, repo: str | None, limit: int) -> list[dict]:
    tokens = [t for t in re.split(r"\s+", query.strip()) if t]
    if not tokens:
        return []

    filters = []
    filter_params: list = []
    if doc_type:
        filters.append("doc_type = ?")
        filter_params.append(doc_type)
    if repo:
        filters.append("LOWER(repo) = LOWER(?)")
        filter_params.append(repo)
    where_extra = (" AND " + " AND ".join(filters)) if filters else ""

    results: dict[str, dict] = {}

    # 1. FTS5 search
    fts_sql = f"""
        SELECT path, repo, topic, doc_type, tags, summary, title, body,
               bm25(docs_fts, 0.0, 0.0, 0.0, 0.0, 10.0, 8.0, 5.0, 1.0) AS score
        FROM docs_fts
        WHERE docs_fts MATCH ?{where_extra}
        ORDER BY score ASC
        LIMIT ?
    """
    try:
        rows = conn.execute(fts_sql, [fts_query(tokens), *filter_params, limit * 2]).fetchall()
    except sqlite3.OperationalError:
        rows = []

    for row in rows:
        p, r, t, dt, tags, summ, title, body, score = row
        results[p] = {
            "path": p,
            "repo": r,
            "topic": t,
            "doc_type": dt,
            "tags": tags,
            "summary": summ,
            "title": title,
            "snippet": make_snippet(summ or body, tokens),
            "score": round(-score, 4),
            "match": "fts5",
        }

    # 2. Hangul / substring fallback when FTS5 has few hits or Hangul tokens exist
    has_hangul = bool(HANGUL_RE.search(query))
    if has_hangul or len(results) < limit:
        for mode in ("AND", "OR"):
            if len(results) >= limit:
                break
            conds = []
            like_params: list = []
            for tok in tokens:
                pat = f"%{tok}%"
                conds.append("(tags LIKE ? OR summary LIKE ? OR title LIKE ? OR body LIKE ? OR repo LIKE ?)")
                like_params.extend([pat, pat, pat, pat, pat])
            joiner = f" {mode} "
            like_sql = f"""
                SELECT path, repo, topic, doc_type, tags, summary, title, body
                FROM docs_meta
                WHERE ({joiner.join(conds)}){where_extra}
                LIMIT ?
            """
            rows = conn.execute(like_sql, [*like_params, limit * 2]).fetchall()
            for row in rows:
                p, r, t, dt, tags, summ, title, body = row
                if p in results:
                    continue
                # Score heuristic for substring matches
                hay_meta = f"{r} {tags} {summ} {title}".lower()
                meta_hits = sum(1 for tok in tokens if tok.lower() in hay_meta)
                body_hits = sum(1 for tok in tokens if tok.lower() in body.lower())
                heur_score = meta_hits * 5.0 + body_hits * 1.0 + (2.0 if dt == "overview" else 0.0)
                results[p] = {
                    "path": p,
                    "repo": r,
                    "topic": t,
                    "doc_type": dt,
                    "tags": tags,
                    "summary": summ,
                    "title": title,
                    "snippet": make_snippet(summ or body, tokens),
                    "score": heur_score,
                    "match": f"like-{mode.lower()}",
                }

    ranked = sorted(results.values(), key=lambda x: (-x["score"], x["doc_type"] != "overview", x["path"]))
    return ranked[:limit]


def main() -> int:
    parser = argparse.ArgumentParser(description="Search oss-analysis reports with SQLite FTS5")
    parser.add_argument("query", help="검색어 (공백 구분)")
    parser.add_argument("--type", choices=["overview", "capability", "question", "guide"], help="문서 종류 필터")
    parser.add_argument("--repo", help="특정 레포 이름 필터")
    parser.add_argument("--limit", type=int, default=10, help="최대 결과 수 (기본 10)")
    parser.add_argument("--json", action="store_true", help="JSON 출력")
    parser.add_argument("--rebuild", action="store_true", help="인덱스 전체 재빌드")
    args = parser.parse_args()

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        ensure_schema(conn, rebuild=args.rebuild)
        sync_index(conn)
        hits = search_docs(conn, args.query, args.type, args.repo, args.limit)
    finally:
        conn.close()

    if args.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return 0

    if not hits:
        print("검색 결과 없음.")
        return 0

    for idx, h in enumerate(hits, 1):
        loc = f"{h['repo']} ({h['topic']}/)" if h["topic"] else h["repo"]
        label = h["summary"] or h["title"] or h["path"]
        print(f"{idx}. [{h['doc_type']}] {loc} — {h['path']}")
        print(f"   {label}")
        if h["snippet"] and h["snippet"] != label:
            print(f"   > {h['snippet']}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
