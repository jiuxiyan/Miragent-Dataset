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
    use error_stack::FrameKind;
    let report = error_stack::Report::new(Ctx2(Ctx1)).attach(Tag("a")).attach(Tag("b"));
    let total = report.frames().count();
    let ctx2 = report.contains::<Ctx2>();
    let tags = report.frames().filter(|f| f.downcast_ref::<Tag>().is_some()).count();
    let attachments = report
        .frames()
        .filter(|f| matches!(f.kind(), FrameKind::Attachment(_)))
        .count();
    println!("chain_frames total={total} ctx2={ctx2} tags={tags} attachments={attachments}");
}
