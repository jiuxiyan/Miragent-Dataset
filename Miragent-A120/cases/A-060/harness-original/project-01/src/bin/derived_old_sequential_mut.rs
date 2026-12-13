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
    // Benign use of 0.7.1's `frames_mut`: one mutable frame at a time, each borrow released
    // before the next `next()` call. Nothing here aliases, so this stays clean — which is what
    // separates "the mutable API is uniformly broken" from "one lifetime shape in it is broken".
    let mut report = error_stack::Report::new(Ctx2(Ctx1)).attach(Tag("a"));
    let mut frames = report.frames_mut();
    let mut visited = 0usize;
    let mut written = 0usize;
    while let Some(frame) = frames.next() {
        visited += 1;
        if frame.is::<Ctx2>() {
            *frame.downcast_mut::<Ctx2>().expect("ctx2 frame") = Ctx2(Ctx1);
            written += 1;
        }
    }
    drop(frames);
    println!("sequential_mut visited={visited} written={written}");
    println!("after_sequential_total={}", report.frames().count());
}
