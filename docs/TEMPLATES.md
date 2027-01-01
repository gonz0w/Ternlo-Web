# Checked HTML templates

[Run the catalog](../CONTRIBUTING.md#checked-template-example) to try the
[Web #7 design](https://github.com/gonz0w/Ternlo-Web/issues/7) with the
[page](../examples/views/page.view) and [row](../examples/views/itemRow.view).
The [handler](../examples/views/app.ternlo) serves synthetic data.

## How the catalog builds

At build time, the [generator](../tools/views.py) checks markup against the
template grammar and field references against the Page and Item models below.
Each `href` requires a `LocalUrl` field. Route names stay outside the template.
Text maps to Ternlo String. Block aliases are local. Shadowing and nested
iteration fail the build. The only partial, itemRow, contains exactly one
li and can only be called inside a ul. Each source has an 8192 UTF-8 byte
limit and up to 32 nesting levels. Together they may generate 512 lines.
Diagnostics identify the template and one-based line and Unicode column.

The [build script](../tools/render.py) stages the generated functions and
[HTML helpers](../templates/html.ternlo.inc) in web.http and the
[link builder](../templates/links.ternlo.inc) in web.routes. This keeps the
host's three-module contract and leaves the shared source files unchanged.
Review these modules and the generator together. Only their checked callers
get the protection of the opaque CheckedHtml and LocalUrl constructors.

At startup, [`Catalog.start`](../tools/catalog.exs) checks the route table
and calls `routes.item_url` for item 7. If `itemShow` is missing or the
builder cannot produce the link, startup fails and the loopback listener
never binds.

Use `routes.item_url` with a positive item ID, optional query text and
optional positive page number. It resolves itemShow and encodes UTF-8 query
values in q, page order before HTML attribute escaping. Targets are limited
to 256 bytes. The page accepts up to 20 items. `http.render_page` produces
the [golden section](../examples/views/page.html), `http.document` adds
the fixed language, title, viewport and main landmark, and `http.render_row`
uses the same generated row function for a list region. NUL in rendered data
or output over 4096 UTF-8 bytes including any layout yields None. The
handler returns an error without partial HTML.

## Why generate views?

A generator can check markup contexts against a closed grammar and map each
field reference to a typed function argument or record access. The normal
Ternlo build then checks those accesses and calls against application types.
A compiler extension could report template errors directly and share the
compiler's type information. It would also require upstream syntax, compiler
changes and coordinated releases for HTML-specific rules. The generator
keeps those rules in Web at the cost of a build step and source mapping.

The [pinned sensor example](https://github.com/gonz0w/Ternlo/blob/24079bbf56c95be938c57486985f6b6325459725/examples/mature/src/app.ternlo#L12-L54)
illustrates pure views, list iteration and option matching. It renders JSON.
Verify generated HTML views with the public toolchain before claiming support.
If a required type boundary cannot be enforced, isolate it in a minimal
[capability review](CAPABILITIES.md) and stop that path. Do not fall back
to unchecked strings.

## What the build accepts

Use reviewed template files as the only source of markup. Parse complete,
balanced elements into a tree. Reject anything outside this initial subset.

- Use literal lowercase `section`, `h1`, `p`, `ul`, `li`, `span` and `a` tags.
  Require explicit end tags, list items directly inside lists and phrasing
  content inside headings, paragraphs and spans. Disallow nested links,
  including through partials. Reject comments, script, style and foreign content.
- Allow a single double-quoted `title` per element and require one
  double-quoted `href` on links only. A title holds literal text or one
  `Text` field. An href holds one `LocalUrl` field. Attribute names are
  fixed. Reject event handlers, enhancement attributes and mixed values.
- In element text, `{{field}}` accepts only `Text`. Resolve simple names
  in the current scope. Reject expressions, calls, raw output and dynamic
  tag names. Treat literal text and title values as plain Unicode too.
- `{{#some note as n}}` binds the value of an option until `{{/some}}`.
  None emits nothing. `{{#each items as item}}` visits a bounded list once
  in order until `{{/each}}`. An empty list emits nothing. Blocks enclose
  complete child nodes. Check all branches even with no sample data.
- `{{> itemRow item}}` calls a statically named partial with one typed
  argument. Resolve names and reject cycles at build time. Check the
  expanded tree at every insertion site, including across block boundaries.
  A partial can produce a checked fragment only in a valid child context.

Generate fixed calls for literal tags, text, titles, links and partials.
Encode literal data as Ternlo string literals with a source-language encoder.
Never splice template tokens into executable source. Keep a source span for
each generated operation and fail the build on an unmapped type error.
Only the renderer assembles `CheckedHtml`. Application strings cannot assert
that type. Both page and region rendering use the same partial function.

## Values at render time

The application passes plain data after checking access. In text, encode
`&`, `<` and `>` as `&amp;`, `&lt;` and `&gt;`. In double-quoted attributes,
also encode `"` and `'` as `&quot;` and `&#39;`. Encode each input character
once, preserve Unicode and reject NUL. Never interpret an existing entity
in data as markup.

Only the named-route builder may supply a `LocalUrl`. For this fixture,
`itemShow` takes a positive integer and emits `/items/` followed by decimal
digits. Optional query pairs use fixed names in declared order with UTF-8
percent-encoded values. Invalid parameters make `routes.item_url` return
`None` before rendering. HTML attribute encoding runs last. There is no
conversion from a free-form URL string. A link conveys no permission to
the destination.

## Walk the fixtures

Each file below is one line with no trailing newline. The proposed input
types are `Page(heading: Text, note: Option<Text>, items: List<Item>)`
and `Item(label: Text, hint: Text, link: LocalUrl)`. The list holds at most
20 items for this fixture. Reject larger inputs before rendering.

**page.view** takes Page.

```html
<section><h1>{{heading}}</h1>{{#some note as n}}<p>{{n}}</p>{{/some}}<ul>{{#each items as item}}{{> itemRow item}}{{/each}}</ul></section>
```

**itemRow.view** takes Item.

```html
<li><a href="{{link}}" title="{{hint}}">{{label}}</a></li>
```

Set heading to `Tea & coffee`, note to Some(`Café <open>`) and supply one
item with label `A < B & C > D`, hint `"Sam's" & more` and route `itemShow`
with ID 7, query `q` set to `a b` and `page` set to `2`. The expected HTML follows.

```html
<section><h1>Tea &amp; coffee</h1><p>Café &lt;open&gt;</p><ul><li><a href="/items/7?q=a%20b&amp;page=2" title="&quot;Sam&#39;s&quot; &amp; more">A &lt; B &amp; C &gt; D</a></li></ul></section>
```

Rendering itemRow alone for a list region must give exactly the substring
from `<li>` through `</li>`. With heading `Empty`, note None and no items,
expect `<section><h1>Empty</h1><ul></ul></section>`.

### Rejected fixtures

Replace the named file with each independent one-line input. Count lines
and Unicode columns from one. Point at the opening brace of a bad slot,
the start of a forbidden name or the first unquoted value character.
Reject at build time with no servable output.

| File | Input | Line, column | Reason |
| --- | --- | --- | --- |
| page.view | `<p>{{missing}}</p>` | 1, 4 | Unknown field |
| page.view | `<p>{{note}}</p>` | 1, 4 | Unwrap the option first |
| page.view | `<p>{{run()}}</p>` | 1, 4 | Expression |
| page.view | `<p>{{{heading}}}</p>` | 1, 4 | Raw markup |
| page.view | `<p onclick="go()">Hi</p>` | 1, 4 | Forbidden attribute |
| page.view | `<script>{{heading}}</script>` | 1, 2 | Forbidden element |
| page.view | `<p title={{heading}}>Hi</p>` | 1, 10 | Unquoted attribute |
| page.view | `<ul>{{#each heading as x}}{{/each}}</ul>` | 1, 5 | Expected a list |
| page.view | `<ul>{{> itemRow heading}}</ul>` | 1, 5 | Expected Item |
| itemRow.view | `<li><a href="{{label}}">Go</a></li>` | 1, 14 | Text cannot supply a URL |

For the unchanged itemRow template, try ID 0. The route builder must reject
it before rendering. Restore ID 7 and set the label to `javascript:example`.
It must appear as visible text without changing the link. These examples supplement the
[security requirements](../SECURITY.md) and [browser contract](BROWSER.md).
