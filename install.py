#!/usr/bin/env python3
"""Install the Data & AI executive committee skill pack. Standard library only.

    python3 install.py                 # copy the skills into ~/.claude/skills
    python3 install.py --dest FOLDER   # another destination (e.g. a project's .claude/skills)
    python3 install.py --zip           # standalone package dist/exco-data-ai.zip (a single skill)

An already installed version is backed up next to the destination folder, in
exco-backups/, before being replaced. Nothing else is touched.
"""
import argparse
import datetime
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "skills")
MAIN = "exco-data-ai"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")


def skills():
    return sorted(d for d in os.listdir(SOURCE) if os.path.isfile(os.path.join(SOURCE, d, "SKILL.md")))


def install(dest):
    os.makedirs(dest, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backups = os.path.join(os.path.dirname(os.path.abspath(dest)), "exco-backups", stamp)
    for name in skills():
        target = os.path.join(dest, name)
        if os.path.exists(target):
            os.makedirs(backups, exist_ok=True)
            shutil.move(target, os.path.join(backups, name))
        shutil.copytree(os.path.join(SOURCE, name), target, ignore=IGNORE)
        print("installed: %s" % target)
    if os.path.isdir(backups):
        print("previous version backed up in %s" % backups)
    print("Open a new Claude session, then type /%s" % MAIN)


def package(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    base = os.path.join(SOURCE, MAIN)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for root, folders, files in os.walk(base):
            folders[:] = [d for d in folders if d != "__pycache__"]
            for f in sorted(files):
                if f == ".DS_Store" or f.endswith(".pyc"):
                    continue
                p = os.path.join(root, f)
                arcname = os.path.join(MAIN, os.path.relpath(p, base))
                if p == os.path.join(base, "SKILL.md"):
                    # claude.ai rejects Claude Code specific front matter keys
                    with open(p, encoding="utf-8") as fh:
                        text = fh.read()
                    z.writestr(arcname, "".join(l for l in text.splitlines(True)
                                                if not l.startswith("argument-hint:")))
                else:
                    z.write(p, arcname)
        for name in skills():
            if name != MAIN:
                z.write(os.path.join(SOURCE, name, "SKILL.md"),
                        "%s/roles/%s.md" % (MAIN, name[len("exco-"):]))
    print("package: %s" % path)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Install the Data & AI executive committee skill pack")
    ap.add_argument("--dest", default=os.path.join(os.path.expanduser("~"), ".claude", "skills"))
    ap.add_argument("--zip", nargs="?", const=os.path.join(HERE, "dist", MAIN + ".zip"))
    a = ap.parse_args(argv)
    if a.zip:
        package(a.zip)
    else:
        install(a.dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
