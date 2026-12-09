#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PRIVATE_PATTERNS = [
    (re.compile(r"/home/[^/\s]+"), "home path"),
    (re.compile(r"/Users/[^/\s]+"), "home path"),
    (re.compile(r"[A-Za-z]:\\Users\\"), "home path"),
    (re.compile(r"\bship\.sh\b"), "private script ship.sh"),
    (re.compile(r"\bportfolio\b", re.IGNORECASE), "reference to the author's portfolio"),
    (re.compile(r"\bagy\b"), "reference to the private tool agy"),
]
TEXT_SUFFIXES = {".md", ".json", ".yml", ".yaml", ".py", ".sh", ".ts", ".js", ".css", ".html", ".txt", ".example", ".toml"}
SKIP_DIRS = {".git", "scripts", ".claude", ".superpowers", "__pycache__", "node_modules"}


def allowed_email(address):
    local, _, domain = address.partition("@")
    return domain.endswith("users.noreply.github.com") or local in {"git", "noreply"} or domain.endswith("example.com")


def check_privacy(text, path):
    errors = []
    for pattern, label in PRIVATE_PATTERNS:
        for match in pattern.finditer(text):
            errors.append(f"{path}: {label}: {match.group(0)}")
    for match in EMAIL_RE.finditer(text):
        if not allowed_email(match.group(0)):
            errors.append(f"{path}: personal email: {match.group(0)}")
    return errors


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        if key and (line.startswith(" ") or not line.strip()):
            fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        key = None
        name, sep, value = line.partition(":")
        if not sep:
            continue
        name, value = name.strip(), value.strip()
        if value in {">", ">-", "|", "|-"}:
            fields[name] = ""
            key = name
        else:
            fields[name] = value.strip("'\"")
    return None


def check_skill(skill_dir):
    path = skill_dir / "SKILL.md"
    if not path.is_file():
        return [f"{skill_dir}: missing SKILL.md"]
    fields = parse_frontmatter(path.read_text(encoding="utf-8"))
    if fields is None:
        return [f"{path}: missing frontmatter"]
    errors = []
    name = fields.get("name", "")
    if name != skill_dir.name:
        errors.append(f"{path}: name '{name}' does not match folder '{skill_dir.name}'")
    if not NAME_RE.match(skill_dir.name) or len(skill_dir.name) > 64:
        errors.append(f"{path}: folder name '{skill_dir.name}' must match {NAME_RE.pattern} and be at most 64 characters")
    description = fields.get("description", "")
    if not 1 <= len(description) <= 1024:
        errors.append(f"{path}: description must be 1 to 1024 characters, found {len(description)}")
    if "<" in description or ">" in description:
        errors.append(f"{path}: description must not contain < or >")
    if fields.get("license") != "MIT":
        errors.append(f"{path}: license must be MIT")
    return errors


def listed_skills(root):
    manifest = root / ".claude-plugin" / "plugin.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    return {Path(p).name for p in data.get("skills", [])}


def text_files(root):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_file() and not set(rel.parts[:-1]) & SKIP_DIRS and rel.parts[0] not in SKIP_DIRS:
            if path.suffix in TEXT_SUFFIXES or path.name in {"LICENSE", "SKILL.md"}:
                yield path, rel


def check_repo(root):
    root = Path(root)
    errors = []
    skills_dir = root / "skills"
    folders = {d.name for d in skills_dir.iterdir() if d.is_dir()} if skills_dir.is_dir() else set()
    listed = listed_skills(root)
    for name in sorted(folders):
        errors.extend(check_skill(skills_dir / name))
        if name not in listed:
            errors.append(f"skills/{name}: not listed in .claude-plugin/plugin.json")
    for name in sorted(listed - folders):
        errors.append(f".claude-plugin/plugin.json: lists ./skills/{name} but the folder does not exist")
    for path, rel in text_files(root):
        errors.extend(check_privacy(path.read_text(encoding="utf-8", errors="replace"), rel.as_posix()))
    return errors


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    errors = check_repo(root)
    for error in errors:
        print(error)
    if errors:
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
