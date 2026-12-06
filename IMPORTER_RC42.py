#!/usr/bin/env python3
"""Import the complete prepared PATCHCORE RC4.2 tree into the existing draft PR."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess

REPO = "https://github.com/nvmods/nicosynth.git"
BRANCH = "patchcore/rc4.2-projet-complet"

def git(*args, cwd=None, capture=False):
    return subprocess.run(["git", *args], cwd=cwd, check=True,
                          text=True, capture_output=capture)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    pack = args.pack.resolve()
    source = pack / "repo"
    manifest = json.loads((pack / "SHA256.json").read_text(encoding="utf-8"))
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*") if p.is_file()}
    if not manifest or set(manifest) != actual:
        raise SystemExit("Pack incomplet ou modifie : inventaire different.")
    for name, expected in manifest.items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or ".git" in relative.parts:
            raise SystemExit("Chemin interdit : " + name)
        file = source / name
        if file.is_symlink() or hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            raise SystemExit("Integrite invalide : " + name)
    print(f"{len(manifest)} fichiers verifies.")
    if args.verify_only:
        return
    destination = (args.destination or (pack.parent / "nicosynth-rc42-pr")).resolve()
    if destination.exists():
        raise SystemExit(f"Destination deja existante : {destination}. Choisir --destination.")
    git("clone", "--branch", BRANCH, "--single-branch", REPO, str(destination))
    for name in manifest:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, target)
    names = sorted(manifest)
    for i in range(0, len(names), 50):
        git("add", "-f", "--", *names[i:i+50], cwd=destination)
    for name in ("LANCER_JUMEAU_MAC.command", "lancer_jumeau_linux.sh"):
        if name in manifest:
            git("update-index", "--chmod=+x", "--", name, cwd=destination)
    if git("status", "--porcelain", cwd=destination, capture=True).stdout.strip():
        git("commit", "-m", "Import complet PATCHCORE RC4.2 MIDI et conception RC4", cwd=destination)
    git("push", "origin", BRANCH, cwd=destination)
    print("PR mise a jour : https://github.com/nvmods/nicosynth/pulls")
    print("Copie de travail :", destination)

if __name__ == "__main__":
    main()
