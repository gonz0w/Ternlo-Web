pure fn escape_slot(s: String, attribute: Bool, left: Int, acc: String) -> Option<String> {
    if text.byte_length(s) > left {
        None
    } else {
        match text.split_first_scalar(s) {
            None => Some(acc),
            Some((code, scalar, rest)) => if code == 0 {
                None
            } else {
                let piece = match code {
                    38 => "&amp;",
                    60 => "&lt;",
                    62 => "&gt;",
                    34 => if attribute { "&quot;" } else { scalar },
                    39 => if attribute { "&#39;" } else { scalar },
                    _ => scalar,
                }
                let budget = left - text.byte_length(piece)
                if budget < 0 { None } else { escape_slot(rest, attribute, budget, "{acc}{piece}") }
            },
        }
    }
}

pub type Item {
    label: String,
    hint: String,
    link: routes.LocalUrl,
}

pub type Page {
    heading: String,
    note: Option<String>,
    items: List<Item>,
}

pub opaque type CheckedHtml {
    value: String,
}

pub pure fn html_string(html: CheckedHtml) -> String { html.value }

// Only the generator and the fixed document shell supply markup.
pure fn markup(state: Option<String>, token: String) -> Option<String> {
    match state {
        None => None,
        Some(acc) => if text.byte_length(token) <= 4096 - text.byte_length(acc) {
            Some("{acc}{token}")
        } else { None },
    }
}

pure fn append_data(state: Option<String>, s: String, attribute: Bool) -> Option<String> {
    match state {
        None => None,
        Some(acc) => escape_slot(s, attribute, 4096 - text.byte_length(acc), acc),
    }
}

pure fn append_text(state: Option<String>, s: String) -> Option<String> {
    append_data(state, s, false)
}

pure fn append_title(state: Option<String>, s: String) -> Option<String> {
    append_data(state, s, true)
}

pure fn append_url(state: Option<String>, link: routes.LocalUrl) -> Option<String> {
    append_data(state, routes.href(link), true)
}

pure fn finish_view(state: Option<String>) -> Option<CheckedHtml> {
    match state {
        None => None,
        Some(value) => Some(CheckedHtml(value: value)),
    }
}

pub pure fn render_row(item: Item) -> Option<CheckedHtml> {
    finish_view(view_row(Some(""), item))
}

pub pure fn render_page(page: Page) -> Option<CheckedHtml> {
    if list.length(page.items) > 20 { None } else { finish_view(view_page(Some(""), page)) }
}

pub pure fn document(page: Page) -> Option<CheckedHtml> {
    if list.length(page.items) > 20 {
        None
    } else {
        let start = "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Tea catalog</title></head><body><main>"
        finish_view(markup(view_page(Some(start), page), "</main></body></html>"))
    }
}
