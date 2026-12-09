#!/usr/bin/env python3
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

MD_LINK = re.compile(
    r"(!?)\[((?:!\[[^\]]*\]\([^)]*\)|[^\[\]])*)\]"
    r"\(\s*(<[^>]+>|(?:[^\s()]|\([^\s()]*\))+)(?:\s+[^)]*)?\)"
)
REF_DEF = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*(<[^>]+>|\S+)", re.M)
REF_IMAGE = re.compile(r"!\[([^\]]*)\]\[([^\]]*)\]")
HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/|[A-Za-z]:\\Users\\[^\\\s]+\\")
PLACEHOLDER = re.compile(r"\b(?:TODO|FIXME|lorem ipsum|coming soon)\b", re.I)
MAX_BYTES = 1024 * 1024
MAX_GIF_BYTES = 5 * 1024 * 1024


class Html(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.no_alt = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "img":
            self.links.append((attrs.get("src") or "", True))
            if not (attrs.get("alt") or "").strip():
                self.no_alt.append(attrs.get("src") or "?")
        elif tag == "a" and attrs.get("href"):
            self.links.append((attrs["href"], False))
        elif tag == "source" and attrs.get("srcset"):
            for item in attrs["srcset"].split(","):
                if item.split():
                    self.links.append((item.split()[0], True))


def strip_code(text):
    out, fence = [], ""
    for line in text.splitlines():
        match = re.match(r"^\s*(`{3,}|~{3,})", line)
        if match and not fence:
            fence = match.group(1)
        elif match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
            fence = ""
        elif not fence:
            out.append(re.sub(r"(`+).+?\1", "", line))
    return "\n".join(out)


def collect(text):
    links, no_alt = [], []

    def scan(part):
        for bang, label, target in MD_LINK.findall(part):
            links.append((target.strip("<>"), bool(bang)))
            if bang and not label.strip():
                no_alt.append(target)
            if not bang:
                scan(label)

    scan(text)
    refs = {name.lower(): target.strip("<>") for name, target in REF_DEF.findall(text)}
    image_refs = {(name or alt).lower() for alt, name in REF_IMAGE.findall(text)}
    no_alt += [name for alt, name in REF_IMAGE.findall(text) if not alt.strip()]
    links += [(target, name in image_refs) for name, target in refs.items()]
    html = Html()
    html.feed(text)
    return links + html.links, no_alt + html.no_alt


def check(readme, root):
    errors, warnings = [], []
    text = readme.read_text(encoding="utf-8")
    prose = strip_code(text)
    links, no_alt = collect(prose)
    for target, image in dict.fromkeys(links):
        if not target:
            errors.append("image without src")
            continue
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        path = unquote(parts.path)
        local = root / path.lstrip("/") if path.startswith("/") else readme.parent / path
        if not local.exists():
            errors.append(f"{'missing image' if image else 'missing link'}: {target}")
            continue
        if image and local.is_file():
            size = local.stat().st_size
            if size > (MAX_GIF_BYTES if local.suffix.lower() == ".gif" else MAX_BYTES):
                warnings.append(f"heavy image ({size // 1024} KB): {target}")
            if local.suffix.lower() == ".svg":
                svg = local.read_text(encoding="utf-8", errors="replace")
                if re.search(r"<(?:script|foreignObject)\b", svg, re.I):
                    errors.append(f"SVG with unsafe elements: {target}")
                if "viewBox" not in svg:
                    warnings.append(f"SVG without viewBox: {target}")
    errors += [f"image without alt text: {item}" for item in no_alt]
    for number, line in enumerate(text.splitlines(), 1):
        if HOME.search(line):
            errors.append(f"line {number}: personal path")
        if PLACEHOLDER.search(line):
            warnings.append(f"line {number}: possible placeholder")
    return errors, warnings


def find_readme(root):
    for folder in (root / ".github", root, root / "docs"):
        if folder.is_dir():
            for item in sorted(folder.iterdir()):
                if item.is_file() and item.name.lower() == "readme.md":
                    return item
    return None


def self_test():
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        (root / "ok (1).png").write_bytes(b"x")
        (root / "README.md").write_text(
            "# A\n![ok](ok%20(1).png)\n[![b](no.png)](https://x.test)\n"
            "![](ok%20(1).png)\n![r][pic]\n[pic]: gone.png\n"
            '<img src="missing.png">\n```\n![x](ignore.png)\n```\n'
            "`![x](ignore2.png)`\n[sec](#a) [web](https://x.test)\n/" "Users/someone/x\nTODO\n",
            encoding="utf-8",
        )
        errors, warnings = check(find_readme(root), root)
        joined = "\n".join(errors)
        assert len(errors) == 6, errors
        for expected in ("no.png", "gone.png", "missing.png", "personal path"):
            assert expected in joined, (expected, errors)
        assert "ignore" not in joined
        assert len(warnings) == 1, warnings
    print("OK: self-test")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if sys.argv[1:] in (["-h"], ["--help"]):
        print("usage: readme_check.py <repo-root> | --self-test")
        return 0
    if len(sys.argv) != 2:
        print("usage: readme_check.py <repo-root> | --self-test")
        return 2
    root = Path(sys.argv[1]).resolve()
    readme = find_readme(root) if root.is_dir() else None
    if not readme:
        print("ERROR: README.md not found")
        return 2
    errors, warnings = check(readme, root)
    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARNING: {item}")
    print(f"{readme.relative_to(root)}: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
