#!/usr/bin/env python3
"""Upload the addon to CurseForge for significant version changes only.

Reads the version from addon/LegacyCrafting/LegacyCrafting.toc. Staged releases:
  - A new major or minor version (2.13.0, 3.0.0) is uploaded automatically on push.
  - Patch versions (2.12.3) are not: they reach the AddOns folder and GitHub, and their notes
    are folded into the next release's changelog.
  - Running the workflow by hand with "force" uploads the current version whatever it is
    (for an urgent fix).
The changelog is every addon/CHANGELOG.md section newer than the last released version.
Released versions are recorded in addon/released.txt and tagged v<version>. Needs CF_API_KEY.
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

def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) + (0,) * (3 - len(re.findall(r"\d+", v)[:3]))

def changelog(version, last):
    """Every changelog section newer than the last release, up to this version."""
    text = open(os.path.join(ROOT, "addon", "CHANGELOG.md"), encoding="utf-8").read()
    parts = []
    for m in re.finditer(r"^## (\S+)\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M):
        v, body = m.group(1), m.group(2).strip()
        if not re.match(r"\d", v):
            continue
        if vtuple(v) <= vtuple(version) and (not last or vtuple(v) > vtuple(last)):
            parts.append(f"### {v}\n\n{body}")
    body = "\n\n".join(parts) or "See the project page for details."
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

def upload(token, version, last, game_versions, data):
    meta = {"changelog": changelog(version, last), "changelogType": "markdown",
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
    last = max(done, key=vtuple) if done else None
    force = os.environ.get("CF_FORCE", "").lower() in ("1", "true", "yes")
    significant = not last or vtuple(version)[:2] != vtuple(last)[:2]
    if not (significant or force):
        forever_versions(token)
        print(f"Token OK. {version} is a patch of {last}; staged until the next minor or major version "
              "(run the workflow by hand with 'force' to release it now).")
        return
    upload(token, version, last, forever_versions(token), build_zip())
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
