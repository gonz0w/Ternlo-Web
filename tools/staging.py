"""Preflight a single fixed package in the checkout's disposable workspace."""
import os
import shutil
import subprocess


def check_space(target, sizes):
    work = target.parent
    if work.is_symlink() or target.is_symlink() or (target / "src").is_symlink():
        raise SystemExit("Refusing linked staging directory")
    work.mkdir(exist_ok=True)
    used = int(subprocess.check_output(["du", "-sk", work]).split()[0]) * 1024
    block = max(4096, os.statvfs(work).f_frsize)
    # Reserve directory entries and round each new file up to whole blocks.
    needed = 2 * block + sum(((size + block - 1) // block + 1) * block
                             for name, size in sizes.items() if not (target / name).exists())
    if used + needed > 256 * 1024**2 or shutil.disk_usage(work).free < needed:
        raise SystemExit("Insufficient staging space in checkout or filesystem")
