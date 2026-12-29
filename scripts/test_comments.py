#!/usr/bin/env python3
"""Runnable check that the repo's comment count does not rise: python3 scripts/test_comments.py."""
import os, subprocess

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r = subprocess.run(["bash", "scripts/comment-ratchet.sh"], cwd=root, capture_output=True, text=True)
assert r.returncode == 0, r.stdout + r.stderr
print("ok")
