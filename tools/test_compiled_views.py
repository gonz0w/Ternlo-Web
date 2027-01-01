"""Synthetic renderer check run by render.py check, outside the approved package."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from views import ROOT, generate


PAGE = r'''<p title="Sam's \{label} &">"\{model.heading}" '{{heading}}</p><span title="{{heading}}">ok</span>'''

# Handwritten expectation, independent of the generator's literal encoder.
# Raw Ternlo strings preserve the backslashes and single braces verbatim.
TEST = r'''
@test
fn literal_round_trip() {
    let page = Page(heading: "A\"'&", note: None, items: [])
    let title = r"Sam&#39;s \{label} &amp;"
    let body = r"\{model.heading}"
    let expected = "<p title=\"{title}\">\"{body}\" 'A\"'&amp;</p><span title=\"A&quot;&#39;&amp;\">ok</span>"
    match render_page(page) {
        Some(html) => assert.equal(html_string(html), expected),
        None => assert.fail("literal page rejected"),
    }
}
'''


def check_literals(compiler, routes):
    generated, _ = generate(PAGE, "<li>{{label}}</li>")
    helpers = (ROOT / "templates/html.ternlo.inc").read_text(encoding="utf-8")
    header = "module web.http\nimport web.routes\nimport std.assert\nimport std.list\nimport std.text\n"
    with TemporaryDirectory(prefix="web-literals-") as directory:
        src = Path(directory)
        (src / "routes.ternlo").write_bytes(routes.read_bytes())
        (src / "http.ternlo").write_text(
            header + helpers + "\n" + generated + TEST, encoding="utf-8")
        subprocess.run([compiler / "bin/ternlo", "test", src], check=True, timeout=60)
