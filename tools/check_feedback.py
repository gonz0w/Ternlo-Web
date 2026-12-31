"""Run the reviewed Web package on the disposable Phase 3C host."""
import os
from pathlib import Path
import subprocess
import sys

from staging import check_space

ROOT = Path(__file__).resolve().parents[1]
PIN = "6836481d6e7915e022bfc955428b0cb6679d2834"
CASES = ("wire", "save", "partial", "early", "cancel", "expiry", "disconnect", "late")


def stage():
    package = ROOT / "examples/feedback"
    work = ROOT / ".work"
    target = work / "feedback"
    files = {name: package / name for name in
             ("ternlo.json", "ternlo.lock", "ternlo.approved")}
    files["src/app.ternlo"] = package / "app.ternlo"
    for name in ("http.ternlo", "routes.ternlo"):
        files["src/" + name] = ROOT / "src" / name
    check_space(target, {name: src.stat().st_size for name, src in files.items()})
    for directory in (work, target, target / "src"):
        if directory.is_symlink():
            sys.exit("Refusing linked staging directory")
        directory.mkdir(exist_ok=True)
    for path in target.rglob("*"):
        if path.is_symlink() or (path != target / "src" and
                                 (path.relative_to(target).as_posix() not in files
                                  or not path.is_file())):
            sys.exit("Unexpected staging entry")
    for name, source in files.items():
        dest = target / name
        if not dest.exists():
            with dest.open("xb") as out:
                out.write(source.read_bytes())
        if dest.read_bytes() != source.read_bytes():
            sys.exit("Stale staging files. Use a fresh Web checkout.")
    return target


def main():
    host = Path(os.environ["TERNLO_FEEDBACK_ROOT"]).resolve()
    if (subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=host).strip()
            != PIN.encode() or subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=host)):
        sys.exit("Expected a clean Ternlo checkout at " + PIN)
    compiler = host / "compiler"
    package = stage()
    for args in (["format", "--check"], ["pkg", "verify"], ["check"]):
        subprocess.run([compiler / "bin/ternlo", *args, package], check=True,
                       cwd=ROOT, timeout=60)
    for case in CASES:
        result = subprocess.run([
            "elixir", "-pa", compiler / "_build/test/lib/ternlo/ebin",
            "-pa", compiler / "_build/m16/h2/ebin",
            ROOT / "tools/feedback_test.exs", compiler, package, case,
        ], cwd=ROOT, timeout=20, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if any(marker in result.stdout for marker in
               (b"proof-a", b"member-a", b"private-marker", b"Good+morning")):
            sys.exit(case + " leaked fixture input to output")
        if result.returncode or b"Result: 1 passed" not in result.stdout:
            sys.stderr.buffer.write(result.stdout)
            sys.exit(case + " failed")
        print(case, "passed", flush=True)


if __name__ == "__main__":
    main()
