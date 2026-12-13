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
    // `attach` on a source-less context puts exactly one real attachment frame on top of the
    // real `Ctx1` frame, so `top.sources()` is `[Ctx1]` — the very Frame `frames.next()`
    // hands out next.
    let mut report = error_stack::Report::new(Ctx1).attach(Tag("attached"));

    let mut frames = report.frames_mut();
    let top = frames.next().expect("attachment frame");
    let child = frames.next().expect("ctx1 frame");

    // Both of these are `&mut Frame` pointing at the same memory, and both are live at once.
    let alias: &mut error_stack::Frame = &mut top.sources_mut()[0];

    *child.downcast_mut::<Ctx1>().expect("ctx1 frame") = Ctx1;
    println!("attach_alias_sees_write={}", alias.downcast_ref::<Ctx1>().is_some());
}
