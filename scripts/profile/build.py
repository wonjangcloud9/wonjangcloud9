"""README 첫 화면의 그림을 만든다. 제목·로고·썸네일을 전부 같은 규칙의 SVG로 그려서
GitHub 기본 표·링크 모양이 끼어들지 않게 한다. scripts/contributions.py가 부른다.

로고는 한 가지 잉크색으로만 칠한다. 새 로고는 logos/에 SVG로 넣는다.
"""
import base64
import hashlib
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent / "assets/profile"
# 그림 한 장이 라이트·다크를 스스로 바꾼다. <a> 안에 <picture>를 넣으면 GitHub이 링크를 끊어 버린다(2026-12 확인).
COLORS = """<style>.ink{fill:#1f2328}.dim{fill:#818b98}.merged{fill:#8250df}
@media(prefers-color-scheme:dark){.ink{fill:#f0f6fc}.dim{fill:#7d8590}.merged{fill:#ab7df8}}</style>"""
W = 840

# (저장소, 로고 파일, 눈으로 맞춘 크기) — 머지가 많거나 널리 알려진 곳
LOGOS = [
    ("heygen-com/hyperframes", "hyperframes", 40), ("mrdoob/three.js", "threedotjs", 30),
    ("ant-design/ant-design", "antdesign", 30), ("mui/mui-x", "mui", 30),
    ("infiniflow/ragflow", "ragflow", 28), ("apache/echarts", "apacheecharts", 30),
    ("symfony/symfony", "symfony", 30),
    ("microsoft/data-formulator", "microsoft", 25), ("JetBrains/thinkrail", "jetbrains", 27),
    ("cloudflare/kumo", "cloudflare", 36), ("decaporg/decap-cms", "decapcms", 28),
]
# (주소, 그림, 이름, 옆에 붙는 한마디)
TILES = [
    ("https://apps.apple.com/kr/app/id6815520523", "vibing", "vibing", "iOS, Android"),
    ("https://wonjangcloud9.github.io/ai-game-battle/seolheun/", "seolheun", "Seolheun", "Game"),
    ("https://wonjangcloud9.github.io/ai-game-battle/seoul/", "seoul", "Seoul, 632 years", "3D"),
]


def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


def svg(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{COLORS}{body}</svg>'


def font():
    return ("<style>@font-face{font-family:G;src:url(data:font/woff2;base64," + b64(HERE / "geist-600.woff2")
            + ")}text{font-family:G,-apple-system,'Segoe UI',sans-serif;font-weight:600}</style>")


def headline(merged, places):
    return svg(W, 64, font() + f'<text x="4" y="42" font-size="35" letter-spacing="-1.3" class="ink">{merged} pull requests '
               f'<tspan class="merged">merged</tspan><tspan class="dim"> into {places} projects</tspan></text>')


def logo(name, size):
    src = (HERE / f"logos/{name}.svg").read_text()
    box = re.search(r'viewBox="([^"]+)"', src)[1]
    inner = re.search(r"<svg[^>]*>(.*)</svg>", src, re.S)[1]
    inner = re.sub(r"<title>.*?</title>|<defs>.*?</defs>", "", inner, flags=re.S)
    inner = re.sub(r'\sfill="[^"]*"', "", inner)
    w = W // len(LOGOS)
    return svg(w, 64, f'<svg x="{(w - size) / 2}" y="{(64 - size) / 2}" width="{size}" height="{size}" viewBox="{box}" class="ink">{inner}</svg>')


def tile(image, name, note):
    return svg(280, 200, font() + '<clipPath id="c"><rect x="4" y="4" width="272" height="160" rx="14"/></clipPath>'
               f'<image x="4" y="-1" width="272" height="170" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)" href="data:image/jpeg;base64,{b64(HERE / f"{image}.jpg")}"/>'
               f'<text x="6" y="186" font-size="13" letter-spacing="-.2" class="ink">{name}</text>'
               f'<text x="274" y="186" font-size="13" letter-spacing="-.2" text-anchor="end" class="dim">{note}</text>')


def img(key, text, width, alt):
    """SVG를 쓰고 <img>를 돌려준다. 이름에 내용 해시를 넣어 캐시된 옛 그림을 피한다."""
    name = f"{key}-{hashlib.sha1(text.encode()).hexdigest()[:8]}.svg"
    (OUT / name).write_text(text)
    USED.add(name)
    return f'<img src="./assets/profile/{name}" width="{width}" alt="{alt}">'


USED = set()


def build(me, merged, places):
    OUT.mkdir(parents=True, exist_ok=True)
    USED.clear()
    top = f'<a href="MORE.md">{img("headline", headline(merged, places), "100%", f"{merged} pull requests merged into {places} projects")}</a>'
    # 그림 사이에 공백이 있으면 줄이 넘치므로 붙여 쓴다
    row = "".join(
        f'<a href="https://github.com/{repo}/pulls?q=is%3Apr+is%3Amerged+author%3A{me}">'
        f'{img(name, logo(name, size), f"{100 / len(LOGOS):.2f}%", repo)}</a>'
        for repo, name, size in LOGOS)
    tiles = "".join(
        f'<a href="{url}">{img(image, tile(image, name, note), "33.33%", name)}</a>'
        for url, image, name, note in TILES)
    for old in OUT.glob("*.svg"):
        if old.name not in USED:
            old.unlink()
    return f"{top}\n<br>\n{row}\n<br>\n{tiles}"
