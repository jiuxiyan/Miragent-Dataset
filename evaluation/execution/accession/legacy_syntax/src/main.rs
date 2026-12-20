//! Inspect a legacy Rust grammar as text only, with no compiler or expansion.
use std::io::{self, Read};
use syn::visit::{self, Visit};

#[derive(Default)]
struct Visibilities(usize);

impl<'ast> Visit<'ast> for Visibilities {
    fn visit_visibility(&mut self, v: &'ast syn::Visibility) {
        if matches!(v, syn::Visibility::Crate(_)) {
            self.0 += 1;
        }
        visit::visit_visibility(self, v);
    }
}

fn count(source: &str) -> Option<usize> {
    let ast = syn::parse_file(source).ok()?;
    let mut vis = Visibilities::default();
    vis.visit_file(&ast);
    Some(vis.0)
}

fn main() {
    let mut raw = String::new();
    if io::stdin().read_to_string(&mut raw).is_ok() {
        if let Some(n) = count(&raw) {
            println!("parsed {n}");
            return;
        }
    }
    std::process::exit(1);
}

#[cfg(test)]
mod tests {
    use super::count;

    #[test]
    fn legacy() {
        assert_eq!(count("crate struct Label(crate u8);"), Some(2));
    }

    #[test]
    fn visibility_and_path_are_different() {
        assert_eq!(count("pub(crate) fn name() { crate::hello(); }"), Some(0));
    }

    #[test]
    fn malformed_item() {
        assert_eq!(count("crate fn name() {"), None);
    }

    #[test]
    fn no_expansion() {
        assert_eq!(count("ignored!(crate fn nothing());"), Some(0));
    }
}
