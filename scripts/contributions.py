#!/usr/bin/env python3
"""MORE.md(긴 소개)의 현황판(원장 실험실) 바로 아래에 접혀 있는 '오픈소스에 보탠 것' 목록을 다시 만든다.

    python3 scripts/contributions.py

gh로 남의 저장소에 낸 PR·이슈를 전부 가져와 MORE.ko.md / MORE.md(영어)의
<!-- contributions:start --> ~ <!-- contributions:end --> 사이를 바꾸고,
첫 화면인 README.md의 <!-- oss:start --> ~ <!-- oss:end --> 로고 표(SHOWCASE)도 고친다.
한국어 설명은 scripts/contributions_ko.json ("owner/repo#번호": "설명")에서 읽고,
없으면 원래 제목을 쓴다 (실행하면 빠진 항목을 알려 준다).
저장소 한 줄 설명은 scripts/contributions_repos.json, 별 수는 실행할 때 가져온다.

숫자 요약(PR·머지·이슈, 위 세 곳)은 현황판 카드 안에 있고 scripts/dashboard.mjs가 그린다.
여기서 만드는 건 그 아래 전체 목록이라 통째로 접어 둔다. 펼치면 프로젝트 표는
위 TOP_REPOS곳, 머지된 것은 최근 RECENT_MERGED개만 바로 보이고 나머지는 한 번 더 접힌다.
EXCLUDE의 저장소는 목록에 넣지 않는다 (고치면 dashboard.mjs의 OSS_EXCLUDE도 같이).
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ME = "wonjangcloud9"
START, END = "<!-- contributions:start -->", "<!-- contributions:end -->"
OSS_START, OSS_END = "<!-- oss:start -->", "<!-- oss:end -->"
EXCLUDE = {"nlutter-study/nlutter-study-2nd"}
TOP_REPOS = 6
RECENT_MERGED = 5
# 첫 화면에 로고로 보일 곳: 머지가 많거나 널리 알려진 곳 (머지된 PR이 있는 곳만, 6의 배수)
SHOWCASE = [
    "heygen-com/hyperframes", "mrdoob/three.js", "ant-design/ant-design", "mui/material-ui", "infiniflow/ragflow", "apache/echarts",
    "usememos/memos", "filamentphp/filament", "symfony/symfony", "emscripten-core/emscripten", "mui/mui-x", "microsoft/data-formulator",
    "lk-geimfari/mimesis", "faker-js/faker", "datafaker-net/datafaker", "JetBrains/thinkrail", "cloudflare/kumo", "Tencent/tdesign-miniprogram",
]
# 주인 프로필 사진이 로고가 아닌 곳
LOGOS = {"mrdoob/three.js": "./assets/logos/three.svg"}


def search(kind):
    out = subprocess.run(
        ["gh", "search", kind, f"--author={ME}", "--limit", "1000",
         "--json", "repository,title,url,number,state,createdAt"],
        check=True, capture_output=True, text=True).stdout
    rows = [r for r in json.loads(out)
            if not r["repository"]["nameWithOwner"].startswith(ME + "/")
            and r["repository"]["nameWithOwner"] not in EXCLUDE]
    for r in rows:
        r["kind"], r["repo"] = kind, r["repository"]["nameWithOwner"]
    return rows


STARS = {}


def load_stars(repos):
    """별 수를 GraphQL 한 번에 50곳씩 묻는다 (한 곳씩 물으면 1분 가까이 걸린다)."""
    for i in range(0, len(repos), 50):
        part = repos[i:i + 50]
        fields = " ".join(
            'r{}: repository(owner:"{}", name:"{}"){{ stargazerCount }}'.format(n, *repo.split("/"))
            for n, repo in enumerate(part))
        out = subprocess.run(["gh", "api", "graphql", "-f", f"query={{ {fields} }}"],
                             check=True, capture_output=True, text=True).stdout
        data = json.loads(out)["data"]
        STARS.update({repo: data[f"r{n}"]["stargazerCount"] for n, repo in enumerate(part)})


def star_count(repo):
    return STARS[repo]


def stars(repo):
    n = star_count(repo)
    return f"{n / 1000:.0f}k" if n >= 10000 else f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def repo_table(rows, ko, about):
    repos = {}
    for r in rows:
        repos.setdefault(r["repo"], []).append(r)
    ranked = sorted(repos.items(), key=lambda kv: (
        -sum(r["state"] == "merged" for r in kv[1]), -len(kv[1]), -star_count(kv[0]), kv[0].lower()))
    head = ["| 프로젝트 | 어떤 저장소인가 | 낸 것 |" if ko else "| Project | What it is | Mine |", "|---|---|---|"]
    out = []
    for repo, items in ranked:
        n_pr = sum(r["kind"] == "prs" for r in items)
        n_merged = sum(r["state"] == "merged" for r in items)
        n_is = len(items) - n_pr
        mine = []
        if n_pr:
            mine.append(f"PR&nbsp;{n_pr}")
        if n_merged:
            mine.append(f"머지&nbsp;{n_merged}" if ko else f"{n_merged}&nbsp;merged")
        if n_is:
            mine.append(f"이슈&nbsp;{n_is}" if ko else f"{n_is}&nbsp;issue" + ("s" if n_is > 1 else ""))
        what = about.get(repo, {}).get("ko" if ko else "en", "")
        name = repo if len(repo.split("/")[1]) < 4 else repo.split("/")[1]
        out.append(f'| **[{name}](https://github.com/{repo})**<br><sub>★ {stars(repo)}</sub> | {what} | {"<br>".join(mine)} |')
    top, rest = out[:TOP_REPOS], out[TOP_REPOS:]
    if not rest:
        return head + top + [""]
    title = f"나머지 프로젝트 {len(rest)}곳" if ko else f"{len(rest)} more projects"
    return head + top + ["", "<details>", f"<summary><b>{title}</b></summary>", "", "<br>", ""] + head + rest + ["", "</details>", ""]


def line(r, ko, texts):
    text = (texts.get(f'{r["repo"]}#{r["number"]}') if ko else None) or r["title"]
    name = r["repo"] if len(r["repo"].split("/")[1]) < 4 else r["repo"].split("/")[1]
    return f'- [{name} #{r["number"]}]({r["url"]}) {text}'


def fold(title, items, ko, texts):
    if not items:
        return []
    return ["<details>", f"<summary><b>{title}</b></summary>", "", "<br>", ""] + [line(r, ko, texts) for r in items] + ["", "</details>", ""]


def block(rows, ko, texts, about):
    rows = sorted(rows, key=lambda r: r["createdAt"], reverse=True)
    prs = [r for r in rows if r["kind"] == "prs"]
    merged = [r for r in prs if r["state"] == "merged"]
    waiting = [r for r in prs if r["state"] == "open"]
    closed = [r for r in prs if r["state"] == "closed"]
    issues = [r for r in rows if r["kind"] == "issues"]
    repos = len({r["repo"] for r in rows})
    out = [START, "<details>"]
    if ko:
        out += ["<summary><b>오픈소스에 보탠 것 하나씩 보기</b></summary>", "", "<br>", "",
                f"쓰다가 걸린 문제를 고쳐서 보내거나 알렸습니다. 한글 입력이나 한국어 자막처럼, 한국어로 써야 보이는 문제가 많습니다. 프로젝트 {repos}곳에 PR {len(prs)}개와 이슈 {len(issues)}개를 냈고, 그중 {len(merged)}개가 머지됐습니다.", "",
                *repo_table(rows, ko, about),
                "**최근 머지된 것**", ""]
    else:
        out += ["<summary><b>Every pull request and issue I sent to other projects</b></summary>", "", "<br>", "",
                f"Problems I hit while using a tool, fixed or reported. Many only show up when you work in Korean, such as IME input and Korean captions. {len(prs)} pull requests and {len(issues)} issues across {repos} projects, {len(merged)} merged so far.", "",
                *repo_table(rows, ko, about),
                "**Recently merged**", ""]
    recent, older = merged[:RECENT_MERGED], merged[RECENT_MERGED:]
    out += [line(r, ko, texts) for r in recent] + [""]
    out += fold(f"그 전에 머지된 PR {len(older)}개" if ko else f"{len(older)} earlier merged pull requests", older, ko, texts)
    out += fold(f"리뷰를 기다리는 PR {len(waiting)}개" if ko else f"{len(waiting)} pull requests in review", waiting, ko, texts)
    out += fold(f"알린 문제 {len(issues)}개" if ko else f"{len(issues)} issues reported", issues, ko, texts)
    out += fold(f"닫힌 PR {len(closed)}개" if ko else f"{len(closed)} closed pull requests", closed, ko, texts)
    out += ["</details>", END]
    return "\n".join(out)


def logos(rows):
    """README 첫 화면: 머지된 곳의 로고만 6칸씩. 누르면 그 저장소에 낸 PR 목록이 열린다."""
    merged = [r for r in rows if r["state"] == "merged"]
    repos = {r["repo"] for r in merged}
    missing = [r for r in SHOWCASE if r not in repos]
    if missing:
        sys.exit(f"SHOWCASE에 머지된 PR이 없는 저장소가 있다: {missing}")
    out = [OSS_START, f'<p align="center"><a href="MORE.md"><b>{len(merged)} merged PRs · {len(repos)} open-source projects</b></a></p>',
           '<table align="center">']
    for i in range(0, len(SHOWCASE), 6):
        out.append("<tr>")
        for repo in SHOWCASE[i:i + 6]:
            owner, name = repo.split("/")
            n = sum(r["repo"] == repo for r in merged)
            label = f"{name} ×{n}" if n > 1 else name
            logo = LOGOS.get(repo, f"https://github.com/{owner}.png?size=96")
            url = f"https://github.com/{repo}/pulls?q=is%3Apr+is%3Amerged+author%3A{ME}"
            out.append(f'<td align="center" width="130"><a href="{url}"><img src="{logo}" width="48" height="48" alt="{repo}"><br><sub>{label}</sub></a></td>')
        out.append("</tr>")
    return "\n".join([*out, "</table>", OSS_END])


def replace_between(path, start, end, new):
    s = path.read_text()
    a, b = s.index(start), s.index(end) + len(end)
    path.write_text(s[:a] + new + s[b:])


def main():
    rows = search("prs") + search("issues")
    load_stars(sorted({r["repo"] for r in rows}))
    texts = json.loads((ROOT / "scripts/contributions_ko.json").read_text())
    about = json.loads((ROOT / "scripts/contributions_repos.json").read_text())
    missing_repo = sorted({r["repo"] for r in rows} - set(about))
    missing = [f'{r["repo"]}#{r["number"]}  {r["title"]}' for r in rows if f'{r["repo"]}#{r["number"]}' not in texts]
    replace_between(ROOT / "README.md", OSS_START, OSS_END, logos(rows))
    for name, ko in (("MORE.ko.md", True), ("MORE.md", False)):
        replace_between(ROOT / name, START, END, block(rows, ko, texts, about))
    if missing_repo:
        print("저장소 설명이 없는 곳 (scripts/contributions_repos.json에 추가):", *missing_repo, sep="\n  ", file=sys.stderr)
    if missing:
        print("한국어 설명이 없는 항목 (scripts/contributions_ko.json에 추가):", *missing, sep="\n  ", file=sys.stderr)


if __name__ == "__main__":
    main()
