"""Compile the Page and Item template contract to private Ternlo functions."""
from dataclasses import dataclass
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/views"
NAME = r"[A-Za-z][A-Za-z0-9_]*"
TAGS = {"section", "h1", "p", "span", "a", "ul", "li"}
PHRASING = {"span", "a"}


class ViewError(ValueError):
    pass


@dataclass(frozen=True)
class Span:
    file: str
    line: int
    column: int
    length: int

    def fail(self, message):
        raise ViewError(f"{self.file}:{self.line}:{self.column}: {message}")


@dataclass
class Node:
    span: Span
    kind: str
    value: str
    children: tuple = ()


def literal(data):
    """Encode plain data, including interpolation delimiters, for Ternlo."""
    escapes = {'\\': '\\\\', '"': '\\"', '{': '{{', '}': '}}', '\n': '\\n', '\t': '\\t'}
    return '"' + ''.join(escapes.get(c, c) for c in data) + '"'


class Parser:
    def __init__(self, file, source):
        self.file, self.source, self.pos = file, source, 0
        if len(source.encode()) > 8192:
            self.at(0).fail("template exceeds 8192 UTF-8 bytes")
        for i, ch in enumerate(source):
            if ord(ch) < 32 and ch not in '\n\t':
                self.at(i).fail("invalid control character")

    def at(self, pos, length=1):
        return Span(self.file, self.source.count('\n', 0, pos) + 1,
                    pos - self.source.rfind('\n', 0, pos), length)

    def take(self, pattern):
        found = re.compile(pattern).match(self.source, self.pos)
        if found:
            self.pos = found.end()
            return found[0]
        return None

    def element(self, depth):
        start = self.pos
        tag = self.take(NAME)
        if tag not in TAGS:
            self.at(start).fail("forbidden element")
        attrs = []
        seen = set()
        while self.take(r"[ \n\t]+") and not self.source.startswith(">", self.pos):
            pos = self.pos
            name = self.take(NAME)
            if name not in ("href", "title") or (name == "href" and tag != "a") or name in seen:
                self.at(pos).fail("forbidden or repeated attribute")
            seen.add(name)
            if not self.take("="):
                self.at(self.pos).fail("expected =")
            if not self.take('"'):
                self.at(self.pos).fail("expected double-quoted value")
            offset = self.pos
            raw = self.take('[^"]*')
            if not self.take('"'):
                self.at(offset).fail("unterminated attribute")
            slot = re.fullmatch(r"\{\{(" + NAME + r")\}\}", raw)
            if not slot and (name == "href" or "{{" in raw or "}}" in raw):
                self.at(offset).fail("expected a single typed field")
            attrs.append(Node(self.at(offset, len(raw)), name if slot else "literal",
                              slot[1] if slot else raw))
        if tag == "a" and "href" not in seen:
            self.at(start).fail("link requires href")
        if not self.take(">"):
            self.at(self.pos).fail("expected >")
        children = self.parse("</" + tag + ">", depth + 1)
        return Node(self.at(start, len(tag)), "tag", tag, (attrs, children))

    def parse(self, end="", depth=0):
        if depth > 32:
            self.at(self.pos).fail("nesting exceeds 32")
        nodes = []
        while self.pos < len(self.source):
            if end and self.source.startswith(end, self.pos):
                self.pos += len(end)
                return nodes
            start = self.pos
            if self.take("<"):
                nodes.append(self.element(depth))
            elif self.take(r"\{\{"):
                stop = self.source.find("}}", self.pos)
                if stop < 0:
                    self.at(start).fail("missing }}")
                token = self.source[self.pos:stop]
                self.pos = stop + 2
                span = self.at(start, self.pos - start)
                block = re.fullmatch(rf"#(each|some) ({NAME}) as ({NAME})", token)
                call = re.fullmatch(rf"> ({NAME}) ({NAME})", token)
                if block:
                    kind, field, alias = block.groups()
                    children = self.parse("{{/" + kind + "}}", depth + 1)
                    nodes.append(Node(span, kind, field, (alias, children)))
                elif call:
                    nodes.append(Node(span, "partial", call[1], (call[2],)))
                elif re.fullmatch(NAME, token):
                    nodes.append(Node(span, "field", token))
                else:
                    span.fail("invalid slot or mismatched block")
            else:
                data = self.take(r"(?:[^<{]|\{(?!\{))+")
                nodes.append(Node(self.at(start, len(data)), "data", data))
        if end:
            self.at(self.pos).fail("expected " + end)
        return nodes


# Only these trusted bindings and compiler-created names can enter expressions.
PAGE = {"heading": ("Text", "model.heading"), "note": ("Option", "model.note"),
        "items": ("List", "model.items")}
ITEM = {"label": ("Text", "model.label"), "hint": ("Text", "model.hint"),
        "link": ("LocalUrl", "model.link")}


def lookup(scope, name, expected, span):
    if name not in scope:
        span.fail("unknown field " + name)
    kind, expression = scope[name]
    if kind != expected:
        span.fail(f"expected {expected}, got {kind}")
    return expression


class Generator:
    def __init__(self):
        self.lines, self.spans = [], {}
        self.indent = 0

    def emit(self, span, line):
        if len(self.lines) >= 512:
            span.fail("generated view exceeds 512 lines")
        self.lines.append(' ' * self.indent + line)
        self.spans[len(self.lines)] = span

    def bind(self, span, expression):
        name = f"out{len(self.lines)}"
        self.emit(span, f"    let {name} = {expression}")
        return name

    def fixed(self, span, state, data):
        return self.bind(span, f"markup({state}, {literal(data)})")

    def render(self, nodes, state, scope, parent="", anchor=False):
        for node in nodes:
            span, kind, value = node.span, node.kind, node.value
            if kind == "tag":
                if (value == "li") != (parent == "ul"):
                    span.fail("ul accepts only li and li requires ul")
                if parent in {"p", "h1", "span", "a"} and value not in PHRASING:
                    span.fail("expected phrasing content")
                if anchor and value == "a":
                    span.fail("nested link")
                attrs, children = node.children
                state = self.fixed(span, state, "<" + value)
                for attr in attrs:
                    url = attr.kind == "href"
                    prefix = ' href="' if url else ' title="'
                    state = self.fixed(attr.span, state, prefix)
                    if attr.kind == "literal":
                        arg = literal(attr.value)
                    else:
                        arg = lookup(scope, attr.value, "LocalUrl" if url else "Text", attr.span)
                    op = "append_url" if url else "append_title"
                    state = self.bind(attr.span, f"{op}({state}, {arg})")
                    state = self.fixed(attr.span, state, '"')
                state = self.fixed(span, state, ">")
                state = self.render(children, state, scope, value, anchor or value == "a")
                state = self.fixed(span, state, "</" + value + ">")
            elif kind in ("field", "data"):
                if parent == "ul" and (kind == "field" or value.strip(" \t\n")):
                    span.fail("text cannot be a list item")
                arg = literal(value) if kind == "data" else lookup(scope, value, "Text", span)
                state = self.bind(span, f"append_text({state}, {arg})")
            elif kind == "partial":
                if value != "itemRow" or span.file == "itemRow.view":
                    span.fail("unknown or recursive partial")
                item = lookup(scope, node.children[0], "Item", span)
                if parent != "ul" or anchor:
                    span.fail("itemRow requires a list")
                state = self.bind(span, f"view_row({state}, {item})")
            else:
                alias, children = node.children
                each = kind == "each"
                arg = lookup(scope, value, "List" if each else "Option", span)
                if alias in scope or (each and any(t == "Item" for t, _ in scope.values())):
                    span.fail("shadowed binding or nested iteration")
                name = f"slot{len(self.lines)}"
                extended = dict(scope, **{alias: ("Item" if each else "Text", name)})
                if each:
                    initial = f"acc{len(self.lines)}"
                    result = self.bind(span, f"list.fold({arg}, {state}, ({initial}, {name}) => " + "{")
                else:
                    initial = state
                    result = self.bind(span, f"match {arg} " + "{")
                    self.emit(span, f"        None => {state},")
                    self.emit(span, f"        Some({name}) => " + "{")
                self.indent += 4 if each else 8
                branch = self.render(children, initial, extended, parent, anchor)
                self.emit(span, "    " + branch)
                self.indent -= 4 if each else 8
                self.emit(span, "    })" if each else "        },")
                if not each:
                    self.emit(span, "    }")
                state = result
        return state

    def function(self, name, model, scope, nodes, parent):
        if not nodes:
            raise ViewError(f"{'page' if model == 'Page' else 'itemRow'}.view:1:1: empty template")
        span = nodes[0].span
        self.emit(span, f"pure fn {name}(initial: Option<String>, model: {model}) -> Option<String> " + "{")
        result = self.render(nodes, "initial", scope, parent)
        self.emit(span, "    " + result)
        self.emit(span, "}")


def generate(page, row):
    gen = Generator()
    partial = Parser("itemRow.view", row).parse()
    if len(partial) != 1 or partial[0].kind != "tag" or partial[0].value != "li":
        raise ViewError("itemRow.view:1:1: expected one li")
    gen.function("view_row", "Item", ITEM, partial, "ul")
    gen.function("view_page", "Page", PAGE, Parser("page.view", page).parse(), "")
    return "\n".join(gen.lines) + "\n", gen.spans
