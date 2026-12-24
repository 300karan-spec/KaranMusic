import json
import os
import re
import sys
import urllib.error
import urllib.request

UPSTREAM_REPOS = ["TeamBitChord/BitChord", "kushagrasinghx/BitChord"]
TARGET_REPO = "300karan-spec/KaranMusic"
CERT_SHA256 = "d8fc5bd2421676939a22044cf12e272b8294592ec178175ce31fc79d2ee64f90"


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
        return f"Karan Music {tag}"
    out = []
    skip_section = False
    for line in notes.splitlines():
        low = line.strip().lower()
        # Drop upstream banner image & Discord support footer
        if line.strip().startswith("![") and "bitchord" in low:
            continue
        if "support channel" in low or "discord.gg/bitchord" in low:
            skip_section = True
            continue
        # Stop skipping when a new ## heading starts
        if line.startswith("## "):
            skip_section = False
            if low == "## build":
                out.append("## Build\n")
                out.append(
                    f"Built and signed automatically by GitHub Actions on "
                    f"[{TARGET_REPO}](https://github.com/{TARGET_REPO}/actions) "
                    f"(certificate SHA-256 `{CERT_SHA256}`)."
                )
                skip_section = True
                continue
        if skip_section:
            continue
        # Inside ## Install, drop TV, Wear OS, and Desktop paragraphs (not built here)
        if low.startswith(("**android tv", "**wear os", "**windows, macos")):
            continue
        # Replace PR / repo / Discord links and brand names
        line = re.sub(
            r"Full list of changes:\s*https?://\S+",
            f"Release page: https://github.com/{TARGET_REPO}/releases/tag/{tag}",
            line,
            flags=re.IGNORECASE,
        )
        line = re.sub(
            r"https?://github\.com/(?:kushagrasinghx|TeamBitChord)(?:/BitChord[^\s\)\]]*)?",
            f"https://github.com/{TARGET_REPO}",
            line,
            flags=re.IGNORECASE,
        )
        line = re.sub(
            r"\[TeamBitChord\]\([^\)]+\)",
            f"[{TARGET_REPO}](https://github.com/{TARGET_REPO})",
            line,
            flags=re.IGNORECASE,
        )
        line = line.replace("BitChord-", "KaranMusic-")
        line = re.sub(r"TeamBitChord/BitChord", TARGET_REPO, line, flags=re.IGNORECASE)
        line = re.sub(r"kushagrasinghx/BitChord", TARGET_REPO, line, flags=re.IGNORECASE)
        line = re.sub(r"TeamBitChord", TARGET_REPO, line, flags=re.IGNORECASE)
        line = re.sub(r"kushagrasinghx", "300karan-spec", line, flags=re.IGNORECASE)
        line = re.sub(r"bitchord", "Karan Music", line, flags=re.IGNORECASE)
        out.append(line)

    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    for forbidden in ("bitchord", "kushagrasinghx", "teambitchord", "discord.gg"):
        assert forbidden not in text.lower(), f"Forbidden brand '{forbidden}' still in cleaned notes!"
    return text or f"Karan Music {tag}"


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
