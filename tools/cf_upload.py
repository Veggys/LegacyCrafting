#!/usr/bin/env python3
"""Upload the addon to CurseForge when its version changes.

Reads the version from addon/LegacyCrafting/LegacyCrafting.toc. If the git tag v<version>
already exists, there's nothing to do. Otherwise it zips addon/LegacyCrafting, uploads it to
the CurseForge project for the WoW: Forever game version, with the top section of
addon/CHANGELOG.md as the changelog, then tags the commit. Needs CF_API_KEY.
Standard library only.
"""
import io, json, os, re, subprocess, sys, urllib.error, urllib.request, uuid, zipfile

PROJECT_ID = 1856904
API = "https://wow.curseforge.com/api"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDON = os.path.join(ROOT, "addon", "LegacyCrafting")

def sh(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True)

def get(path, token):
    req = urllib.request.Request(API + path, headers={"X-Api-Token": token})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())

def forever_versions(token):
    types = get("/game/version-types", token)
    tids = [t["id"] for t in types if "forever" in (t.get("name", "") + t.get("slug", "")).lower()]
    if not tids:
        sys.exit("No 'Forever' game version type found. Types: " + ", ".join(t.get("name", "?") for t in types))
    vers = [v for v in get("/game/versions", token) if v.get("gameVersionTypeID") in tids]
    if not vers:
        sys.exit("No game versions found for the Forever type.")
    best = max(vers, key=lambda v: v["id"])  # newest Forever patch
    print(f"Game version: {best.get('name')} (id {best['id']})")
    return [best["id"]]

def changelog(version):
    text = open(os.path.join(ROOT, "addon", "CHANGELOG.md"), encoding="utf-8").read()
    m = re.search(r"^## " + re.escape(version) + r"\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    body = m.group(1).strip() if m else "See the project page for details."
    return f"## Legacy Crafting Companion {version}\n\n{body}\n"

def build_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, files in os.walk(ADDON):
            for f in sorted(files):
                if ".bak" in f:
                    continue
                full = os.path.join(dirpath, f)
                z.write(full, os.path.relpath(full, os.path.dirname(ADDON)))
    return buf.getvalue()

def upload(token, version, game_versions, data):
    meta = {"changelog": changelog(version), "changelogType": "markdown",
            "displayName": f"Legacy Crafting Companion {version}",
            "gameVersions": game_versions, "releaseType": "release"}
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"metadata\"\r\n\r\n{json.dumps(meta)}\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"LegacyCrafting-{version}.zip\"\r\n"
            f"Content-Type: application/zip\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(f"{API}/projects/{PROJECT_ID}/upload-file", data=body, method="POST",
                                 headers={"X-Api-Token": token, "Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            print("Uploaded:", r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"Upload failed: HTTP {e.code} {e.read().decode()[:500]}")

def main():
    token = os.environ.get("CF_API_KEY")
    if not token:
        print("CF_API_KEY isn't set; skipping the CurseForge upload.")
        return
    toc = open(os.path.join(ADDON, "LegacyCrafting.toc"), encoding="utf-8").read()
    version = re.search(r"## Version: (\S+)", toc).group(1)
    tag = "v" + version
    released = os.path.join(ROOT, "addon", "released.txt")
    done = open(released).read().split() if os.path.exists(released) else []
    if version in done or sh("git", "rev-parse", "-q", "--verify", "refs/tags/" + tag).returncode == 0:
        forever_versions(token)  # still confirms the token works and the Forever version is found
        print(f"Token OK. {version} is already released; nothing to upload.")
        return
    upload(token, version, forever_versions(token), build_zip())
    # Record it, so a later push of the same version doesn't upload it twice
    with open(released, "a") as f:
        f.write(version + "\n")
    for cmd in (("git", "config", "user.name", "github-actions[bot]"),
                ("git", "config", "user.email", "41898299+github-actions[bot]@users.noreply.github.com"),
                ("git", "add", "addon/released.txt"),
                ("git", "commit", "-m", f"Released {version} on CurseForge"),
                ("git", "tag", tag)):
        sh(*cmd)
    for _ in range(3):
        if sh("git", "pull", "--rebase", "origin", "main").returncode == 0 and sh("git", "push", "origin", "main", tag).returncode == 0:
            break
    print(f"Released {version} and tagged {tag}.")

if __name__ == "__main__":
    main()
