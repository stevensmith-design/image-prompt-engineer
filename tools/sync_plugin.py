#!/usr/bin/env python3
"""Generate the directory edition in plugin/ from the GitHub edition in image-prompt-engineer/.

    python3 tools/sync_plugin.py                  regenerate plugin/skills/ and plugin/LICENSE.md
    python3 tools/sync_plugin.py --check          fail if plugin/ is stale or breaks the directory rules
    python3 tools/sync_plugin.py --check --version-warning
                                                  same, but a version that wasn't raised is only a warning
    python3 tools/sync_plugin.py --release-prep   bump the patch version and add a CHANGELOG entry
                                                  if plugin/ differs from origin/directory (used by
                                                  tools/release_directory.sh)

image-prompt-engineer/ is the only copy anyone edits. Text that only applies to the GitHub edition
(scripts, clipboard, API keys, install commands) is wrapped in markers on their own lines:

    <!-- github-only:start -->            dropped from the directory edition
    <!-- github-only:start replace=NAME -->   replaced by tools/directory-edition/replacements/NAME.md
    <!-- github-only:end -->

Standard library only. Nothing in plugin/ other than skills/ and LICENSE.md is written by this script:
plugin.json, the icon, README.md, PRIVACY.md and CHANGELOG.md are hand-written.
"""

import argparse
import datetime
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "image-prompt-engineer"
PLUGIN = ROOT / "plugin"
GENERATED_SKILLS = PLUGIN / "skills"
SKILL_NAME = "image-prompt-engineer"
REPLACEMENTS = ROOT / "tools" / "directory-edition" / "replacements"
PLUGIN_JSON = PLUGIN / ".claude-plugin" / "plugin.json"
DIRECTORY_REF = "origin/directory"
# The root LICENSE is copied here. The directory only accepts .md, .json and .png files, so the copy
# gets a .md extension (GitHub still recognises LICENSE.md as the licence).
LICENSE_OUT = "LICENSE.md"

# Folders of the GitHub edition that never ship in the directory edition.
GITHUB_ONLY_DIRS = {"scripts"}
# Files ignored wherever they appear in the source.
IGNORED_NAMES = {".DS_Store"}
IGNORED_DIRS = {"__pycache__"}

# The frontmatter description is YAML, where markers can't go, so its GitHub-only sentence is
# removed as an exact string. If the description is rewritten, the sync fails until this is updated.
FRONTMATTER_REMOVALS = {
    "SKILL.md": [" Optionally generates the image through an API when the user has a key.",
                 " (including splitting an image made with them into layers, or a transparent cut-out)"],
}

START_RE = re.compile(r"^\s*<!--\s*github-only:start(?:\s+replace=([A-Za-z0-9_-]+))?\s*-->\s*$")
END_RE = re.compile(r"^\s*<!--\s*github-only:end\s*-->\s*$")
ANY_MARKER_RE = re.compile(r"github-only:(start|end)")

# Directory rules (non-Verified publisher).
ALLOWED_EXTENSIONS = {".md", ".json", ".png"}
IMAGE_EXTENSIONS = {".png"}
# The directory reads the icon from .claude-plugin/icon.png and nowhere else (ICON_PLACED_ELSEWHERE).
ICON_PATH = ".claude-plugin/icon.png"
MAX_TOTAL_TEXT = 512000   # bytes; total must stay below this (500 KiB)
MAX_FILE_TEXT = 262144    # bytes; each non-image file must stay below this (256 KiB)
README_MIN_WORDS = 40
PLUGIN_JSON_REQUIRED = ["name", "displayName", "version", "description", "author", "license"]

# Text that must never appear anywhere in plugin/ (case-sensitive unless marked (?i)).
FORBIDDEN = [
    ("git clone", r"\bgit clone\b"),
    ("pip install", r"\bpip3? install\b"),
    ("npm", r"\bnpm\b"),
    ("npx", r"\bnpx\b"),
    ("uvx", r"\buvx\b"),
    ("bunx", r"\bbunx\b"),
    ("curl", r"\bcurl\b"),
    ("wget", r"\bwget\b"),
    ("brew install", r"\bbrew install\b"),
    ("export ", r"\bexport "),
    ("_API_KEY", r"_API_KEY"),
    ("x-goog-api-key", r"(?i)x-goog-api-key"),
    ("Authorization: Bearer", r"(?i)authorization:\s*bearer"),
    ("generate.py", r"generate\.py"),
    ("copy_prompt", r"copy_prompt"),
    ("pbcopy", r"\bpbcopy\b"),
    ("settings.json", r"settings\.json"),
    ("hooks.json", r"hooks\.json"),
    (".mcp.json", r"\.mcp\.json"),
    ("python3", r"\bpython3\b"),
]

# Explicit allow-list. Prose may say that the GitHub edition has optional clipboard and
# API-generation scripts, and link to its README for how to install it. Those sentences name no
# script, command or variable, so they pass the FORBIDDEN rules without an exemption.
# If a sentence about the GitHub edition ever has to name something on the FORBIDDEN list, add the
# exact text here, with the file it's in and why. Each entry is blanked out before the scan, in that
# file only, and nowhere else.
ALLOWLIST = [
    # {"file": "README.md", "text": "...exact sentence...", "why": "..."},
]

# The portal's word check: no web addresses, bare domains, emails, download/install wording,
# variables, agent files, hook names, CLI options, character codes or odd links anywhere in plugin/,
# except in the files below and in plugin.json's link fields. It matches words, so prose can trip it.
ADDRESS_EXEMPT_FILES = {"README.md", "CHANGELOG.md", "LICENSE.md"}
PLUGIN_JSON_LINK_FIELDS = {"homepage", "repository", "url", "documentationUrl", "supportUrl",
                           "privacyPolicyUrl", "icon"}
TLDS = r"com|org|net|dev|io|ai|app|co|so|sh|me|gg|xyz|google|gov|edu|uk|jp|de|fr|us|info|biz|cloud|tech|site"
ADDRESS_RULES = [
    ("web address", r"(?i)\b(?:https?|ftp)://|\bwww\."),
    ("bare domain", rf"(?i)\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:{TLDS})\b(?![-\w])"),
    ("email address", r"[\w.+-]+@[\w-]+\.[\w.]+"),
    ("download", r"(?i)\bdownload"),
    ("install", r"(?i)\binstall"),
    ("variable", r"\$\{?[A-Za-z_][A-Za-z0-9_.]*\}?"),
    ("agent file", r"(?i)\b(?:CLAUDE|AGENTS|GEMINI)\.md\b"),
    ("hook name", r"\b(?:SessionStart|SessionEnd|PreToolUse|PostToolUse|UserPromptSubmit|SubagentStop|PreCompact)\b"),
    ("CLI option", r"(?<![\w-])--[a-zA-Z][\w-]*"),
    ("character code", r"&#x?[0-9a-fA-F]+;"),
    ("code that looks like an address", r"\bwindow\.(?:top|location|parent)\b"),
    ("link with a space in its target", r"\]\([^)]*\s[^)]*\)"),
]

SHELL_LANGS = {"sh", "bash", "zsh", "shell", "console", "terminal", "powershell", "ps1", "cmd", "bat", "fish"}
SHELL_LINE_RE = re.compile(
    r"^\s*(\$|>|#!|sudo\b|cd\b|ls\b|cp\b|mv\b|rm\b|mkdir\b|chmod\b|git\b|pip3?\b|python3?\b|node\b|npm\b|npx\b|"
    r"uvx?\b|bunx?\b|curl\b|wget\b|brew\b|export\b|source\b|claude\b|echo\b|cat\b|sh\b|bash\b|zsh\b)"
)


class SyncError(Exception):
    pass


# ---------------------------------------------------------------------------------------------
# Generation

def transform(text, rel):
    """Drop github-only regions, insert replacements, apply frontmatter removals."""
    for old in FRONTMATTER_REMOVALS.get(rel, []):
        n = text.count(old)
        if n != 1:
            raise SyncError(
                f"{SRC.name}/{rel}: expected the frontmatter text {old!r} exactly once, found it {n} times.\n"
                f"  The description was probably rewritten. Update FRONTMATTER_REMOVALS in tools/sync_plugin.py\n"
                f"  so the GitHub-only sentence is still removed from the directory edition."
            )
        text = text.replace(old, "")

    out = []
    region = None  # (start line number, replacement name)
    for no, line in enumerate(text.split("\n"), 1):
        m_start, m_end = START_RE.match(line), END_RE.match(line)
        if m_start:
            if region:
                raise SyncError(f"{SRC.name}/{rel}:{no}: nested github-only:start (the open region starts at line {region[0]})")
            region = (no, m_start.group(1))
            continue
        if m_end:
            if not region:
                raise SyncError(f"{SRC.name}/{rel}:{no}: github-only:end without a matching start")
            name = region[1]
            region = None
            if name:
                path = REPLACEMENTS / f"{name}.md"
                if not path.is_file():
                    raise SyncError(f"{SRC.name}/{rel}:{no}: replacement {name!r} not found at {path.relative_to(ROOT)}")
                out.extend(path.read_text(encoding="utf-8").strip("\n").split("\n"))
            else:
                out.append(None)  # removal point: collapse blank lines around it below
            continue
        if ANY_MARKER_RE.search(line):
            raise SyncError(f"{SRC.name}/{rel}:{no}: github-only marker must be on its own line, exactly as documented")
        if region is None:
            out.append(line)
    if region:
        raise SyncError(f"{SRC.name}/{rel}:{region[0]}: github-only:start without a matching end")

    # Where a region was removed, two blank lines (the ones around it) become one.
    result = []
    for i, line in enumerate(out):
        if line is None:
            continue
        if line.strip() == "" and result and result[-1].strip() == "" and i > 0 and out[i - 1] is None:
            continue
        result.append(line)
    return "\n".join(result).rstrip("\n") + "\n"


def source_files():
    """Relative paths of the files in image-prompt-engineer/ that belong in the directory edition."""
    files, errors = [], []
    for dirpath, dirnames, filenames in os.walk(SRC):
        rel_dir = Path(dirpath).relative_to(SRC)
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in IGNORED_DIRS and not (rel_dir == Path(".") and d in GITHUB_ONLY_DIRS)
        )
        for name in sorted(filenames):
            if name in IGNORED_NAMES:
                continue
            rel = (rel_dir / name).as_posix()
            if Path(dirpath, name).is_symlink():
                errors.append(f"{SRC.name}/{rel}: is a symlink; the directory edition can't contain links")
            elif not name.endswith(".md"):
                errors.append(
                    f"{SRC.name}/{rel}: only .md files can go into the directory edition. Move it under "
                    f"{SRC.name}/{'/'.join(sorted(GITHUB_ONLY_DIRS))}/ if it's GitHub-only, or add it to "
                    f"GITHUB_ONLY_DIRS in tools/sync_plugin.py."
                )
            else:
                files.append(rel)
    if errors:
        raise SyncError("\n".join(errors))
    return files


def generate(dest):
    """Write skills/<name>/... and the licence copy under dest. Returns the relative paths written."""
    written = []
    for rel in source_files():
        text = transform((SRC / rel).read_text(encoding="utf-8"), rel)
        target = dest / "skills" / SKILL_NAME / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        written.append(f"skills/{SKILL_NAME}/{rel}")
    shutil.copyfile(ROOT / "LICENSE", dest / LICENSE_OUT)
    written.append(LICENSE_OUT)
    return written


def generated_tree(base):
    """Files under base/skills plus the licence copy, as {relative path: bytes}."""
    tree = {}
    skills = base / "skills"
    if skills.exists():
        for p in sorted(skills.rglob("*")):
            if p.is_file() or p.is_symlink():
                tree[p.relative_to(base).as_posix()] = p.read_bytes() if p.is_file() else b"<symlink>"
    if (base / LICENSE_OUT).exists():
        tree[LICENSE_OUT] = (base / LICENSE_OUT).read_bytes()
    return tree


def sync():
    with tempfile.TemporaryDirectory() as tmp:
        generate(Path(tmp))
        fresh = generated_tree(Path(tmp))
    current = generated_tree(PLUGIN)
    changed = []
    for rel, data in fresh.items():
        if current.get(rel) != data:
            target = PLUGIN / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            changed.append(rel)
    for rel in current:
        if rel not in fresh:
            (PLUGIN / rel).unlink()
            changed.append(rel + " (removed)")
    # Drop empty folders left in plugin/skills/.
    if GENERATED_SKILLS.exists():
        for d in sorted(GENERATED_SKILLS.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
    if changed:
        print("sync: updated " + ", ".join(f"plugin/{c}" for c in changed))
    else:
        print("sync: plugin/skills/ and plugin/LICENSE.md already up to date")


# ---------------------------------------------------------------------------------------------
# Checks

def check_drift(failures):
    with tempfile.TemporaryDirectory() as tmp:
        generate(Path(tmp))
        fresh = generated_tree(Path(tmp))
    current = generated_tree(PLUGIN)
    diffs = []
    for rel in sorted(set(fresh) | set(current)):
        a, b = current.get(rel), fresh.get(rel)
        if a == b:
            continue
        if a is None:
            diffs.append(f"missing from plugin/: {rel}")
        elif b is None:
            diffs.append(f"not generated from the source (remove it): plugin/{rel}")
        else:
            diffs.extend(difflib.unified_diff(
                a.decode("utf-8", "replace").splitlines(), b.decode("utf-8", "replace").splitlines(),
                f"plugin/{rel} (current)", f"plugin/{rel} (generated)", lineterm=""))
    if diffs:
        failures.append(
            "drift: plugin/skills/ or plugin/LICENSE.md differ from what image-prompt-engineer/ generates. "
            "Run: python3 tools/sync_plugin.py\n" + "\n".join("    " + d for d in diffs)
        )


def plugin_files():
    """Every entry under plugin/, as (path, is_symlink), without following links."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(PLUGIN, followlinks=False):
        for name in dirnames + filenames:
            entries.append(Path(dirpath, name))
    return sorted(entries)


# Only the picture: no metadata such as C2PA content credentials (caBX), text or EXIF. The directory
# refused the icon while it carried a C2PA block.
PNG_ALLOWED_CHUNKS = {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS"}


def check_png_chunks(p, rel, failures):
    data = p.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        failures.append(f"not a PNG file: plugin/{rel}")
        return
    i, extra = 8, []
    while i + 8 <= len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        kind = data[i + 4:i + 8]
        if kind not in PNG_ALLOWED_CHUNKS:
            extra.append(kind.decode("latin-1"))
        i += 12 + n
        if kind == b"IEND":
            break
    if i != len(data):
        failures.append(f"data after the end of the PNG: plugin/{rel}")
    if extra:
        failures.append(f"PNG carries metadata ({', '.join(extra)}); keep only the picture: plugin/{rel}")


def check_files_and_sizes(failures):
    total, largest, texts = 0, (None, -1), {}
    images = []
    for p in plugin_files():
        rel = p.relative_to(PLUGIN).as_posix()
        if p.is_symlink():
            failures.append(f"symlink not allowed: plugin/{rel}")
            continue
        if p.is_dir():
            continue
        if p.name == ".DS_Store":
            failures.append(f".DS_Store not allowed: plugin/{rel}")
            continue
        if rel.startswith(".claude-plugin/") and rel not in (".claude-plugin/plugin.json", ICON_PATH):
            failures.append(f"only plugin.json and icon.png go in .claude-plugin/: plugin/{rel}")
        if p.suffix.lower() in IMAGE_EXTENSIONS and rel != ICON_PATH:
            failures.append(f"the only image allowed is the icon, at plugin/{ICON_PATH}: plugin/{rel}")
        if p.suffix.lower() not in ALLOWED_EXTENSIONS:
            failures.append(f"file type not allowed (only .md, .json, .png): plugin/{rel}")
        if p.suffix.lower() in IMAGE_EXTENSIONS:
            check_png_chunks(p, rel, failures)
            images.append(p.name)
            continue
        size = p.stat().st_size
        total += size
        if size > largest[1]:
            largest = (rel, size)
        if size >= MAX_FILE_TEXT:
            failures.append(f"file too large: plugin/{rel} is {size} bytes (limit: under {MAX_FILE_TEXT})")
        texts[rel] = p.read_text(encoding="utf-8", errors="replace")
    # The directory refuses a version whose text names a bundled image (in backticks, a code block, a
    # command or a script) as a file the plugin could run. Only plugin.json's icon field may name it.
    for rel, text in texts.items():
        if rel == ".claude-plugin/plugin.json":
            continue
        for name in images:
            if name in text:
                failures.append(f"plugin/{rel} names the image {name!r}; describe it in words instead")
    if total >= MAX_TOTAL_TEXT:
        failures.append(f"text too large: {total} bytes in total (limit: under {MAX_TOTAL_TEXT})")
    print(f"size: {total} bytes of text in total (limit {MAX_TOTAL_TEXT}); "
          f"largest: plugin/{largest[0]} at {largest[1]} bytes (limit {MAX_FILE_TEXT})")
    return texts, total, largest


def check_markers(texts, failures):
    for rel, text in texts.items():
        open_at = None
        for no, line in enumerate(text.split("\n"), 1):
            if START_RE.match(line):
                if open_at:
                    failures.append(f"nested github-only marker: plugin/{rel}:{no} (open since line {open_at})")
                open_at = no
            elif END_RE.match(line):
                if not open_at:
                    failures.append(f"unmatched github-only:end: plugin/{rel}:{no}")
                open_at = None
            elif ANY_MARKER_RE.search(line):
                failures.append(f"malformed github-only marker: plugin/{rel}:{no}")
        if open_at:
            failures.append(f"unmatched github-only:start: plugin/{rel}:{open_at}")


def check_forbidden(texts, failures):
    for rel, text in texts.items():
        for entry in ALLOWLIST:
            if entry["file"] == rel:
                text = text.replace(entry["text"], " " * len(entry["text"]))
        for label, pattern in FORBIDDEN:
            for m in re.finditer(pattern, text):
                line_no = text.count("\n", 0, m.start()) + 1
                line = text.split("\n")[line_no - 1].strip()
                failures.append(f"forbidden text {label!r}: plugin/{rel}:{line_no}: {line[:120]}")
        if rel in ADDRESS_EXEMPT_FILES:
            continue
        if rel == ".claude-plugin/plugin.json":
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue  # reported by load_plugin_json
            text = json.dumps(strip_link_fields(data), indent=1, ensure_ascii=False)
        for label, pattern in ADDRESS_RULES:
            for m in re.finditer(pattern, text):
                line_no = text.count("\n", 0, m.start()) + 1
                failures.append(f"directory word check ({label}): plugin/{rel}:{line_no}: {m.group(0)!r} in "
                                f"{text.split(chr(10))[line_no - 1].strip()[:100]}")


def strip_link_fields(value):
    """plugin.json without its link fields (homepage, url, ...), which may hold web addresses."""
    if isinstance(value, dict):
        return {k: strip_link_fields(v) for k, v in value.items() if k not in PLUGIN_JSON_LINK_FIELDS}
    if isinstance(value, list):
        return [strip_link_fields(v) for v in value]
    return value


def check_readme(texts, failures):
    text = texts.get("README.md")
    if text is None:
        failures.append("plugin/README.md is missing")
        return
    prose, blocks, fence, block = [], [], None, None
    for line in text.split("\n"):
        m = re.match(r"^\s*(`{3,}|~{3,})(.*)$", line)
        if fence is None and m:
            fence, block = m.group(1), {"lang": m.group(2).strip().lower(), "lines": []}
        elif fence is not None and line.strip().startswith(fence):
            blocks.append(block)
            fence = None
        elif fence is not None:
            block["lines"].append(line)
        else:
            prose.append(line)
    words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", re.sub(r"\(https?://[^)]*\)", "", "\n".join(prose))))
    if words < README_MIN_WORDS:
        failures.append(f"plugin/README.md has {words} words outside code blocks (minimum {README_MIN_WORDS})")
    for b in blocks:
        lang = b["lang"].split()[0] if b["lang"] else ""
        if lang in SHELL_LANGS or any(SHELL_LINE_RE.match(l) for l in b["lines"]):
            failures.append("plugin/README.md has a code block that looks like a shell command:\n    "
                            + "\n    ".join(b["lines"][:5]))
    return words


def load_plugin_json(failures):
    if not PLUGIN_JSON.is_file():
        failures.append("plugin/.claude-plugin/plugin.json is missing")
        return None
    try:
        data = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        failures.append(f"plugin/.claude-plugin/plugin.json is not valid JSON: {e}")
        return None
    for key in PLUGIN_JSON_REQUIRED:
        if not data.get(key):
            failures.append(f"plugin.json is missing {key!r}")
    icon = data.get("icon")
    if not icon:
        failures.append("plugin.json is missing 'icon'")
    elif not (PLUGIN / icon).resolve().is_file() or PLUGIN.resolve() not in (PLUGIN / icon).resolve().parents:
        failures.append(f"plugin.json icon {icon!r} not found inside plugin/")
    elif icon != "./" + ICON_PATH:
        failures.append(f"plugin.json icon is {icon!r}; set it to './{ICON_PATH}'")
    if data.get("version") and parse_version(data["version"]) is None:
        failures.append(f"plugin.json version {data['version']!r} is not MAJOR.MINOR.PATCH")
    return data


def parse_version(v):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(v).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def git(*args, binary=False):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def directory_branch_state():
    """None if origin/directory doesn't exist; otherwise (changed paths, version there)."""
    if git("rev-parse", "--verify", "--quiet", DIRECTORY_REF + "^{commit}") is None:
        return None
    listing = git("ls-tree", "-r", "-z", DIRECTORY_REF, "--", "plugin") or ""
    theirs = {}
    for entry in filter(None, listing.split("\0")):
        meta, path = entry.split("\t", 1)
        theirs[path] = meta.split()[2]
    ours = {}
    for p in plugin_files():
        if p.is_file() and not p.is_symlink():
            rel = p.relative_to(ROOT).as_posix()
            ours[rel] = git("hash-object", "--", rel).strip()
    changed = sorted(p for p in set(ours) | set(theirs) if ours.get(p) != theirs.get(p))
    their_json = git("show", f"{DIRECTORY_REF}:plugin/.claude-plugin/plugin.json")
    try:
        their_version = json.loads(their_json).get("version") if their_json else None
    except json.JSONDecodeError:
        their_version = None
    return changed, their_version


def check_version(data, failures, warnings, warn_only):
    state = directory_branch_state()
    if state is None:
        print(f"version: {DIRECTORY_REF} not found, version check skipped")
        return
    changed, their_version = state
    if not changed:
        print(f"version: plugin/ matches {DIRECTORY_REF}, version check not needed")
        return
    ours = parse_version((data or {}).get("version"))
    theirs = parse_version(their_version) if their_version else None
    if ours is not None and (theirs is None or ours > theirs):
        print(f"version: {data['version']} > {their_version} on {DIRECTORY_REF}")
        return
    msg = (f"version: plugin/ differs from {DIRECTORY_REF} ({len(changed)} files) but plugin.json version "
           f"{(data or {}).get('version')} is not greater than {their_version} there. "
           f"Run tools/release_directory.sh to bump it.")
    (warnings if warn_only else failures).append(msg)


def check(warn_only):
    failures, warnings = [], []
    check_drift(failures)
    texts, total, largest = check_files_and_sizes(failures)
    check_markers(texts, failures)
    check_forbidden(texts, failures)
    words = check_readme(texts, failures)
    data = load_plugin_json(failures)
    check_version(data, failures, warnings, warn_only)
    for w in warnings:
        print("WARNING " + w)
    if failures:
        print(f"FAIL: {len(failures)} problem(s) in plugin/:")
        for f in failures:
            print("  - " + f)
        return 1
    print(f"PASS: plugin/ is in sync and meets the directory rules ({len(texts)} text files, {total} bytes, "
          f"largest plugin/{largest[0]} {largest[1]} bytes, README {words} words"
          f"{', ' + str(len(warnings)) + ' warning(s)' if warnings else ''})")
    return 0


# ---------------------------------------------------------------------------------------------
# Release helper

def release_prep():
    failures = []
    data = load_plugin_json(failures)
    if failures:
        print("\n".join(failures))
        return 1
    state = directory_branch_state()
    if state is None:
        print(f"release: {DIRECTORY_REF} not found: first release, keeping version {data['version']}")
        return 0
    changed, their_version = state
    if not changed:
        print(f"release: plugin/ matches {DIRECTORY_REF}, nothing to release")
        return 0
    ours, theirs = parse_version(data["version"]), parse_version(their_version or "0.0.0")
    if ours > theirs:
        print(f"release: version already raised ({their_version} -> {data['version']})")
        return 0
    new = f"{theirs[0]}.{theirs[1]}.{theirs[2] + 1}"
    raw = PLUGIN_JSON.read_text(encoding="utf-8")
    raw_new, n = re.subn(r'("version"\s*:\s*")[^"]*(")', rf"\g<1>{new}\g<2>", raw, count=1)
    if n != 1:
        print("release: couldn't find the version field in plugin.json")
        return 1
    PLUGIN_JSON.write_text(raw_new, encoding="utf-8")

    changelog = PLUGIN / "CHANGELOG.md"
    text = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n"
    files = "\n".join(f"- `{p.removeprefix('plugin/')}`" for p in changed)
    entry = (f"## {new} — {datetime.date.today().isoformat()}\n\n"
             f"Updated from the GitHub edition. Changed files:\n\n{files}\n\n")
    m = re.search(r"^## ", text, re.M)
    text = text[:m.start()] + entry + text[m.start():] if m else text.rstrip("\n") + "\n\n" + entry
    changelog.write_text(text.rstrip("\n") + "\n", encoding="utf-8")
    print(f"release: bumped {their_version} -> {new}; added a plugin/CHANGELOG.md entry for {len(changed)} files")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify plugin/ instead of writing it")
    ap.add_argument("--version-warning", action="store_true",
                    help="with --check: report a version that wasn't raised as a warning, not a failure")
    ap.add_argument("--release-prep", action="store_true", help="bump the patch version and CHANGELOG if needed")
    args = ap.parse_args()
    try:
        if args.release_prep:
            return release_prep()
        if args.check:
            return check(args.version_warning)
        sync()
        return 0
    except SyncError as e:
        print(f"FAIL: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
