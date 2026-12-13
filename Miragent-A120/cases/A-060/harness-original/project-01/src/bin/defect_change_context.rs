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
    // Entered through `change_context` instead of `attach`: same aliasing, different public
    // constructor path.
    let mut report = error_stack::Report::new(Ctx1).change_context(Ctx2(Ctx1));

    let mut frames = report.frames_mut();
    let top = frames.next().expect("location frame");
    let child = frames.next().expect("ctx2 frame");
    let alias: &mut error_stack::Frame = &mut top.sources_mut()[0];

    *child.downcast_mut::<Ctx2>().expect("ctx2 frame") = Ctx2(Ctx1);
    println!("change_context_alias_sees_write={}", alias.downcast_ref::<Ctx2>().is_some());
}
