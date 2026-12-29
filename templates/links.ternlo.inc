pure fn hex_digit(n: Int) -> String {
    match list.first(list.drop(["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "A", "B", "C", "D", "E", "F"], n)) {
        Some(digit) => digit,
        None => "",
    }
}

pure fn octet(n: Int) -> String {
    let high = hex_digit(n / 16)
    let low = hex_digit(n % 16)
    "%{high}{low}"
}

pure fn encode_query_scalar(code: Int, scalar: String) -> String {
    match code {
        48..=57 => scalar,
        65..=90 => scalar,
        97..=122 => scalar,
        45 => scalar,
        46 => scalar,
        95 => scalar,
        126 => scalar,
        _ => if code < 128 {
            octet(code)
        } else {
            let last = octet(128 + code % 64)
            if code < 2048 {
                let lead = octet(192 + code / 64)
                "{lead}{last}"
            } else {
                let middle = octet(128 + (code / 64) % 64)
                if code < 65536 {
                    let lead = octet(224 + code / 4096)
                    "{lead}{middle}{last}"
                } else {
                    let lead = octet(240 + code / 262144)
                    let second = octet(128 + (code / 4096) % 64)
                    "{lead}{second}{middle}{last}"
                }
            }
        },
    }
}

pure fn query_value(s: String, left: Int, acc: String) -> Option<String> {
    if text.byte_length(s) > left { None } else {
        match text.split_first_scalar(s) {
            None => Some(acc),
            Some((code, scalar, rest)) => if code == 0 { None } else {
                let piece = encode_query_scalar(code, scalar)
                let budget = left - text.byte_length(piece)
                if budget < 0 { None } else { query_value(rest, budget, "{acc}{piece}") }
            },
        }
    }
}

pub opaque type LocalUrl {
    path: String,
}

pub pure fn href(link: LocalUrl) -> String { link.path }

// Fixed public GET paths for the catalog, region, empty state and item.
pub pure fn catalog() -> Option<Router> {
    match segment(bytes[105, 116, 101, 109, 115]) {
        None => None,
        Some(items) => match segment(bytes[114, 101, 103, 105, 111, 110]) {
            None => None,
            Some(region) => match segment(bytes[101, 109, 112, 116, 121]) {
                None => None,
                Some(empty) => compile([
                    route("home", []),
                    route("region", [Fixed(region)]),
                    route("empty", [Fixed(empty)]),
                    route("itemShow", [Fixed(items), Integer("id")]),
                ]),
            },
        },
    }
}

pub pure fn item_url(id: Int, query: Option<String>, page: Option<Int>) -> Option<LocalUrl> {
    match catalog() {
        None => None,
        Some(table) => match url(table, "itemShow", map { "id": Id(id) }) {
            None => None,
            Some(path) => {
                let base = match query {
                    None => Some(path),
                    Some(raw) => query_value(raw, 256 - text.byte_length(path) - 3, "{path}?q="),
                }
                match base {
                    None => None,
                    Some(prefix) => {
                        let separator = if query == None { "?" } else { "&" }
                        let target = match page {
                            None => prefix,
                            Some(n) => if n > 0 { "{prefix}{separator}page={n}" } else { "" },
                        }
                        if target == "" || text.byte_length(target) > 256 {
                            None
                        } else { Some(LocalUrl(path: target)) }
                    },
                }
            },
        },
    }
}
