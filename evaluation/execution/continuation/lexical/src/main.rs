//! Extra check for reviewer projections. Input is text, never expanded, loaded as a crate or executed.
//! The only output indicates agreement and whether syn accepted both texts.
use proc_macro2::{Span, TokenStream, TokenTree};
use std::io::{self, Read};
use std::ops::Range;

type Record = (usize, usize, String);

fn append(
    into: &mut Vec<Record>,
    span: Span,
    label: String,
    omit: &[Range<usize>],
) -> Result<(), ()> {
    let r = span.byte_range();
    if r.is_empty() {
        return Err(());
    }
    for blank in omit {
        if blank.start <= r.start && r.end <= blank.end {
            return Ok(());
        }
        if blank.start < r.end && blank.end > r.start {
            return Err(());
        }
    }
    into.push((r.start, r.end, label));
    Ok(())
}

fn visit(input: TokenStream, omit: &[Range<usize>], out: &mut Vec<Record>) -> Result<(), ()> {
    for item in input {
        match item {
            TokenTree::Group(g) => {
                append(
                    out,
                    g.span_open(),
                    format!("open {:?}", g.delimiter()),
                    omit,
                )?;
                visit(g.stream(), omit, out)?;
                append(
                    out,
                    g.span_close(),
                    format!("close {:?}", g.delimiter()),
                    omit,
                )?;
            }
            TokenTree::Punct(p) => append(
                out,
                p.span(),
                format!("p {} {:?}", p.as_char(), p.spacing()),
                omit,
            )?,
            TokenTree::Literal(l) => append(out, l.span(), format!("l {}", l), omit)?,
            TokenTree::Ident(i) => append(out, i.span(), format!("i {}", i), omit)?,
        }
    }
    Ok(())
}

fn compare(buf: &[u8]) -> Result<bool, ()> {
    let n = buf.iter().position(|b| *b == b'\n').ok_or(())?;
    let header = std::str::from_utf8(&buf[..n]).map_err(|_| ())?;
    let nums = header
        .split_whitespace()
        .map(str::parse::<usize>)
        .collect::<Result<Vec<usize>, _>>()
        .map_err(|_| ())?;
    if nums.len() % 2 != 0 || buf[n + 1..].len() % 2 != 0 {
        return Err(());
    }
    let size = (buf.len() - n - 1) / 2;
    let (before, after) = buf[n + 1..].split_at(size);
    let mut spans = Vec::new();
    let mut pos = 0;
    for pair in nums.chunks_exact(2) {
        let (a, b) = (pair[0], pair[1]);
        if a < pos || a >= b || b > size || before[pos..a] != after[pos..a] {
            return Err(());
        }
        for j in a..b {
            let want = match before[j] {
                b'\n' | b'\r' => before[j],
                _ => b' ',
            };
            if want != after[j] {
                return Err(());
            }
        }
        spans.push(a..b);
        pos = b;
    }
    if before[pos..] != after[pos..] {
        return Err(());
    }
    let a = std::str::from_utf8(before).map_err(|_| ())?;
    let b = std::str::from_utf8(after).map_err(|_| ())?;
    let mut left = Vec::new();
    let mut right = Vec::new();
    visit(a.parse().map_err(|_| ())?, &spans, &mut left)?;
    visit(b.parse().map_err(|_| ())?, &[], &mut right)?;
    if left != right {
        return Err(());
    }
    Ok(syn::parse_file(a).is_ok() && syn::parse_file(b).is_ok())
}

fn main() {
    let mut input = Vec::new();
    io::stdin()
        .take(16 * 1024 * 1024 + 1)
        .read_to_end(&mut input)
        .expect("local input");
    if input.len() > 16 * 1024 * 1024 {
        std::process::exit(2);
    }
    match compare(&input) {
        Ok(true) => println!("matched parsed"),
        Ok(false) => println!("matched lexical"),
        Err(()) => std::process::exit(1),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn check(a: &str, b: &str, s: &str) -> Result<bool, ()> {
        compare(format!("{s}\n{a}{b}").as_bytes())
    }
    #[test]
    fn retains_production_tokens() {
        assert_eq!(check("// x\nfn f(){}", "    \nfn f(){}", "0 4"), Ok(true));
        assert!(check("// x\nfn f(){}", "    \nfn g(){}", "0 4").is_err());
    }
    #[test]
    fn rejects_partial_token_masks() {
        assert!(check("fn foo(){}", "fn f  (){}", "4 6").is_err());
    }
    #[test]
    fn accepts_whole_doc_ranges() {
        assert_eq!(check("/// x\nfn f(){}", "     \nfn f(){}", "0 5"), Ok(true));
    }
    #[test]
    fn respects_non_ascii_origins() {
        assert_eq!(
            check("// 中\nfn a(){}", "      \nfn a(){}", "0 6"),
            Ok(true)
        );
    }
}
