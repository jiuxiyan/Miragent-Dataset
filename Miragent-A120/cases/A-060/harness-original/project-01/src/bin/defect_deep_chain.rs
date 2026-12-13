#![forbid(unsafe_code)]
#[derive(Debug)]
struct Ctx1;
impl std::fmt::Display for Ctx1 {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { f.write_str("ctx1") }
}
impl std::error::Error for Ctx1 {}

#[derive(Debug)]
struct Ctx2(Ctx1);
impl std::fmt::Display for Ctx2 {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { f.write_str("ctx2") }
}
impl std::error::Error for Ctx2 {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> { Some(&self.0) }
}

#[derive(Debug)]
struct Tag(&'static str);
impl std::fmt::Display for Tag {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { f.write_str(self.0) }
}

fn main() {
    // Two attachments over one context: the middle frame's only source is the Frame the
    // iterator hands out next.
    let mut report = error_stack::Report::new(Ctx1)
        .attach(Tag("inner"))
        .attach(Tag("outer"));

    let mut frames = report.frames_mut();
    let _outer = frames.next().expect("outer attachment");
    let mid = frames.next().expect("inner attachment");
    let leaf = frames.next().expect("ctx1 frame");
    let alias: &mut error_stack::Frame = &mut mid.sources_mut()[0];

    *leaf.downcast_mut::<Ctx1>().expect("ctx1 frame") = Ctx1;
    println!("deep_chain_alias_sees_write={}", alias.downcast_ref::<Ctx1>().is_some());
}
