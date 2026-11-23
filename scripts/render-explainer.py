#!/usr/bin/env python3
"""레포 explainer 원고를 HTML로 만들고 페이지 링크를 확인한다.

사용법: python scripts/render-explainer.py <explainer 폴더 또는 원고 ...>
  예: python scripts/render-explainer.py reports/book-to-skill/explainer
  출력 이름: overview.archify.md → overview.html, detail-<id>.archify.md → <id>.html
  원본 clone은 경로에서 찾는다: <기준>/reports/<repo>/explainer → <기준>/repos/<repo> (주제 폴더도 같다).
  이것을 --repo-root로 넘기므로 @source path는 원본 레포 기준 경로이고, 인용은 원고의 repo_revision에서 읽는다.
  archify CLI는 ARCHIFY_BIN 환경 변수, 없으면 ~/.agents/skills/archify/bin/archify.mjs.
  렌더 뒤 `page:` 링크(<a class="page-link">) 대상이 같은 폴더에 있는지 본다. archify는 이것을 검사하지 않는다.
  렌더 실패나 없는 링크가 있으면 종료 코드 1.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ARCHIFY = os.environ.get("ARCHIFY_BIN", str(Path.home() / ".agents/skills/archify/bin/archify.mjs"))


def output_for(md):
    if md.name == "overview.archify.md":
        return md.with_name("overview.html")
    return md.with_name(md.name[len("detail-"):-len(".archify.md")] + ".html")


def clone_for(md):
    parts = md.resolve().parts
    i = len(parts) - 1 - parts[::-1].index("reports")
    return Path(*parts[:i], "repos", parts[i + 1])


def render(md):
    clone = clone_for(md)
    if not (clone / ".git").exists():
        return f"원본 clone이 없다: {clone}"
    r = subprocess.run(["node", ARCHIFY, "finalize", "explainer", str(md), str(output_for(md)),
                        "--repo-root", str(clone), "--json"], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        return (r.stderr or r.stdout)[:300]
    if d.get("status") == "pass":
        return None
    return "; ".join(x.get("message", "") for x in d.get("diagnostics", []))[:300] or d.get("status")


def main(args):
    if not args:
        sys.exit(__doc__)
    drafts = sorted({p.resolve() for a in map(Path, args)
                     for p in ([a] if a.is_file() else a.glob("*.archify.md"))
                     if p.name == "overview.archify.md" or p.name.startswith("detail-")})
    bad = 0
    for md in drafts:  # 같은 폴더를 동시에 렌더하면 archify delivery lock이 충돌하므로 차례로 돌린다
        err = render(md)
        print(f"{'FAIL' if err else 'ok  '} {md}" + (f": {err}" if err else ""))
        bad |= bool(err)
    for html in sorted({output_for(md) for md in drafts}):
        if html.exists():
            for href in re.findall(r'class="page-link" href="([^"]+)"', html.read_text()):
                if not (html.parent / href).exists():
                    print(f"MISSING {html} -> {href}")
                    bad = 1
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
