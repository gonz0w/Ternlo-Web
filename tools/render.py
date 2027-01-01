"""Stage the checked catalog and verify its approved inputs before serving."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

from staging import check_space

from views import EXAMPLE, ROOT, ViewError, generate

PIN = "3f90ec449f12789f7eb4c3fd3234b5ff191a2349"
TARGET = ROOT / ".work/views"


def sources():
    def template(name):
        with (EXAMPLE / name).open("rb") as source:
            data = source.read(8193)
        if len(data) > 8192:
            raise ViewError(f"{name}:1:1: template exceeds 8192 UTF-8 bytes")
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ViewError(f"{name}: invalid UTF-8 at byte {exc.start + 1}") from exc

    generated, spans = generate(template("page.view"), template("itemRow.view"))
    routes = (ROOT / "src/routes.ternlo").read_text()
    http = (ROOT / "src/http.ternlo").read_text().replace(
        "import std.list", "import std.list\nimport std.text")
    http += "\n" + (ROOT / "templates/html.ternlo.inc").read_text() + "\n"
    routes += "\n" + (ROOT / "templates/links.ternlo.inc").read_text()
    offset = http.count("\n")
    return {
        "ternlo.json": (EXAMPLE / "ternlo.json").read_bytes(),
        "src/app.ternlo": (EXAMPLE / "app.ternlo").read_bytes(),
        "src/routes.ternlo": routes.encode(),
        "src/http.ternlo": (http + generated).encode(),
    }, {line + offset: span for line, span in spans.items()}


def stage(files, review):
    receipts = ("ternlo.lock", "ternlo.approved")
    if not review:
        for name in receipts:
            files[name] = (EXAMPLE / name).read_bytes()
    check_space(TARGET, {name: len(data) for name, data in files.items()})
    for path in (TARGET.parent, TARGET, TARGET / "src"):
        if path.is_symlink():
            raise ViewError("linked build directory")
        path.mkdir(exist_ok=True)
    for path in TARGET.rglob("*"):
        name = path.relative_to(TARGET).as_posix()
        if path.is_symlink() or (name != "src" and
                                 (not path.is_file() or name not in files.keys() | set(receipts))):
            raise ViewError("unexpected file in views build")
    for name, data in files.items():
        path = TARGET / name
        if not path.exists():
            with path.open("xb") as output:
                output.write(data)
        if path.read_bytes() != data:
            raise ViewError(f"stale {name}, use a fresh Web checkout")


def diagnose(output, spans):
    for line in output.splitlines():
        match = re.search(r"http\.ternlo:(\d+):\d+ (.*)", line)
        if match and int(match[1]) in spans:
            spans[int(match[1])].fail(match[2])
    raise ViewError(output.strip() or "compiler check failed")


def build(compiler, review=False):
    files, spans = sources()
    stage(files, review)
    cli = compiler / "bin/ternlo"
    checked = subprocess.run([cli, "check", TARGET / "src"], cwd=ROOT, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if checked.returncode:
        diagnose(checked.stdout, spans)
    if not review:
        for args in (["pkg", "verify"], ["check"]):
            subprocess.run([cli, *args, TARGET], cwd=ROOT, check=True, timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("stage", "check", "serve"))
    args = parser.parse_args()
    if not os.environ.get("TERNLO_VIEWS_ROOT"):
        raise ViewError("set TERNLO_VIEWS_ROOT to the clean Ternlo checkout")
    host = Path(os.environ["TERNLO_VIEWS_ROOT"]).resolve()
    if (subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=host).strip() != PIN.encode()
            or subprocess.check_output(["git", "status", "--porcelain"], cwd=host)):
        raise ViewError("expected clean Ternlo checkout at " + PIN)
    compiler = host / "compiler"
    build(compiler, args.action == "stage")
    if args.action == "stage":
        print("Generated sources for manual review only in .work/views/src")
        return
    command = ["elixir", "-pa", compiler / "_build/test/lib/ternlo/ebin",
               "-pa", compiler / "_build/m16/h2/ebin", ROOT / "tools/catalog.exs",
               compiler, TARGET, args.action]
    if args.action == "check":
        from test_compiled_views import check_literals

        check_literals(compiler, TARGET / "src/routes.ternlo")
        subprocess.run([compiler / "bin/ternlo", "test", TARGET / "src"], check=True, timeout=60)
        subprocess.run(command, check=True, timeout=25)
    else:
        os.execvp("elixir", command)


if __name__ == "__main__":
    try:
        main()
    except (ViewError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
