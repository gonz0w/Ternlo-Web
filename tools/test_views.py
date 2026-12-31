"""Build-time template checks. No host or compiler required."""
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import check_feedback
import render

from views import EXAMPLE, ViewError, generate, literal


class StagingTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / ".work"
        self.work.mkdir()
        for source in ("examples/feedback", "src"):
            shutil.copytree(check_feedback.ROOT / source, self.root / source)
        changes = [patch.object(check_feedback, "ROOT", self.root),
                      patch.object(render, "TARGET", self.work / "views")]
        for change in changes:
            change.start()
            self.addCleanup(change.stop)

    def views(self):
        render.stage({"src/app.ternlo": b"example"}, False)

    def test_refuse_before_writing(self):
        for refusal in (patch("subprocess.check_output", return_value=b"262144 .work"),
                        patch("shutil.disk_usage", return_value=SimpleNamespace(free=0))):
            with refusal:
                for stage in (check_feedback.stage, self.views):
                    with self.subTest(stage=stage), self.assertRaisesRegex(SystemExit, "space"):
                        stage()
        self.assertEqual(list(self.work.iterdir()), [])

    def test_reuse_and_preserve_changes(self):
        for stage, name, error in ((check_feedback.stage, "feedback", SystemExit),
                                   (self.views, "views", ViewError)):
            stage()
            path = self.work / name / "src/app.ternlo"
            before = path.stat()
            stage()
            self.assertEqual(path.stat().st_mtime_ns, before.st_mtime_ns)
            path.write_bytes(b"held")
            with self.assertRaises(error):
                stage()
            self.assertEqual(path.read_bytes(), b"held")


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.page = (EXAMPLE / "page.view").read_text()
        self.row = (EXAMPLE / "itemRow.view").read_text()

    def reject(self, source, column, row=False, line=1):
        name = "itemRow" if row else "page"
        with self.assertRaises(ViewError) as failure:
            generate(self.page if row else source, source if row else self.row)
        self.assertTrue(str(failure.exception).startswith(f"{name}.view:{line}:{column}:"),
                        str(failure.exception))

    def test_design_diagnostics(self):
        for bad, column in [
            ("<p>{{missing}}</p>", 4), ("<p>{{note}}</p>", 4),
            ("<p>{{run()}}</p>", 4), ("<p>{{{heading}}}</p>", 4),
            ('<p onclick="go()">Hi</p>', 4), ("<script>{{heading}}</script>", 2),
            ("<p title={{heading}}>Hi</p>", 10),
            ("<ul>{{#each heading as x}}{{/each}}</ul>", 5),
            ("<ul>{{> itemRow heading}}</ul>", 5),
        ]:
            with self.subTest(bad=bad):
                self.reject(bad, column)
        self.reject('<li><a href="{{label}}">Go</a></li>', 14, row=True)
        self.reject("<section>\n<p>🐦é{{missing}}</p></section>", 6, line=2)

    def test_closed_grammar(self):
        for bad in [
            "<li>x</li>", "<ul>hello</ul>", "<p><section></section></p>",
            '<p title="bad{{heading}}">a</p>', '<p title="a" title="b"></p>',
            '<p hx-get="/"></p>', '<p style="color:red"></p>',
            '<a href="/x">text</a>', "<a>text</a>", '<p href="{{heading}}"></p>',
            "<!--x-->", "<p/>", "<{{heading}}></x>", "<p></h1>",
            "<p>{{#some note as n}}</p>{{/some}}", "{{#each items as x}}",
            "{{#some note as x}}{{unknown}}{{/some}}", "<p>\0</p>",
            "<p>{{> missing heading}}</p>", "{{> page heading}}",
            "<p>{{#each items as x}}{{> itemRow x}}{{/each}}</p>",
            "{{#some note as n}}<p>{{n}}</p>{{/some}}{{n}}",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ViewError):
                generate(bad, self.row)
        for bad in [
            '<li><a href="{{link}}"><a href="{{link}}">x</a></a></li>',
            '<li><a href="{{link}}" title="{{link}}">x</a></li>',
            "<li>{{link}}</li>", "<li>{{> itemRow item}}</li>", "<span>x</span>",
        ]:
            with self.subTest(bad=bad), self.assertRaises(ViewError):
                generate(self.page, bad)

    def test_fixed_calls_and_spans(self):
        source, spans = generate(self.page, self.row)
        self.assertIn("view_row(", source)
        self.assertNotIn("{{", source)
        self.assertEqual({s.file for s in spans.values()}, {"page.view", "itemRow.view"})
        self.assertEqual(literal('{x}'), '"{{x}}"')
        self.assertEqual(literal('a"b'), '"a\\"b"')
        self.assertEqual(literal('a\\b'), '"a\\\\b"')
        self.assertEqual(generate(self.page, self.row), (source, spans))

    def test_generated_diagnostics_and_budget(self):
        from render import diagnose, sources

        files, spans = sources()
        lines = files["src/http.ternlo"].decode().splitlines()
        for code, file, column in (("model.heading", "page.view", 14),
                                   ("model.link", "itemRow.view", 14)):
            line = next(i for i, text in enumerate(lines, 1) if code in text)
            with self.assertRaises(ViewError) as failure:
                diagnose(f"src/http.ternlo:{line}:8 E1001 type mismatch", spans)
            self.assertEqual(str(failure.exception), f"{file}:1:{column}: E1001 type mismatch")
        with self.assertRaises(ViewError):
            diagnose("unmapped type error", spans)
        for source in ["🐦" * 2049, "<section>" * 33, "<span></span>" * 200]:
            with self.assertRaises(ViewError):
                generate(source, self.row)

    def test_literals_never_enter_source_as_expressions(self):
        source, _ = generate('<p title="{name} &">"\\{model.note} {{heading}}</p>', self.row)
        self.assertIn('"{{name}} &"', source)
        self.assertIn(literal('"\\{model.note} '), source)
        self.assertNotIn("itemRow item", source)


if __name__ == "__main__":
    unittest.main()
