import json
import os
import re
import sys
import urllib.error
import urllib.request

UPSTREAM_REPOS = ["TeamBitChord/BitChord", "kushagrasinghx/BitChord"]
TARGET_REPO = "300karan-spec/KaranMusic"


def gh_get(url: str):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def parse_version(tag: str):
    raw = tag.lstrip("v").split("-", 1)[0]
    parts = [int(p) if p.isdigit() else 0 for p in raw.split(".")]
    is_pre = "-" in tag
    return parts, is_pre


def is_newer(a: str, b: str) -> bool:
    pa, pre_a = parse_version(a)
    pb, pre_b = parse_version(b)
    for i in range(max(len(pa), len(pb))):
        va = pa[i] if i < len(pa) else 0
        vb = pb[i] if i < len(pb) else 0
        if va != vb:
            return va > vb
    return pre_b and not pre_a


def clean_notes(notes: str, tag: str) -> str:
    if not notes:
        return f"Karan Music {tag} (synced from upstream)."
    lines = []
    skip_section = False
    for line in notes.splitlines():
        low = line.lower()
        if "support channel" in low or "discord.gg" in low:
            skip_section = True
            continue
        if skip_section and (line.startswith("#") or line.strip() == ""):
            if line.startswith("#"):
                skip_section = False
            else:
                continue
        if skip_section:
            continue
        if "github actions" in low or "certificate sha-256" in low or "bitchordtv" in low:
            continue
        line = re.sub(
            r"https?://github\.com/(?:kushagrasinghx|TeamBitChord)/BitChord[^\s\)]*",
            f"https://github.com/{TARGET_REPO}",
            line,
        )
        line = line.replace("BitChord", "Karan Music").replace("bitchord", "Karan Music")
        lines.append(line)
    cleaned = "\n".join(lines).strip()
    return cleaned or f"Karan Music {tag}"


def write_output(key: str, value: str):
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")
    print(f"{key}={value}")


def main():
    force_tag = os.environ.get("FORCE_TAG", "").strip()
    best = None
    best_repo = None

    if force_tag:
        for repo in UPSTREAM_REPOS:
            rel = gh_get(f"https://api.github.com/repos/{repo}/releases/tags/{force_tag}")
            if rel:
                best = rel
                best_repo = repo
                break
        if not best:
            print(f"Forced tag {force_tag} not found in upstream repos", file=sys.stderr)
            sys.exit(1)
    else:
        for repo in UPSTREAM_REPOS:
            rel = gh_get(f"https://api.github.com/repos/{repo}/releases/latest")
            if not rel or rel.get("draft") or rel.get("prerelease"):
                continue
            tag = rel.get("tag_name", "")
            if not tag:
                continue
            if best is None or is_newer(tag, best["tag_name"]):
                best = rel
                best_repo = repo

    if not best:
        write_output("should_build", "false")
        return

    tag = best["tag_name"]
    existing = gh_get(f"https://api.github.com/repos/{TARGET_REPO}/releases/tags/{tag}")
    if existing and not force_tag:
        print(f"Release {tag} already exists on {TARGET_REPO}. Skipping.")
        write_output("should_build", "false")
        return

    notes_path = os.environ.get("NOTES_FILE", "release_notes.md")
    with open(notes_path, "w", encoding="utf-8") as f:
        f.write(clean_notes(best.get("body", ""), tag))

    write_output("should_build", "true")
    write_output("tag", tag)
    write_output("source_repo", best_repo)


if __name__ == "__main__":
    main()
