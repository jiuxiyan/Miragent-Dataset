


trait T1 {
    #[allow(dead_code)]
    fn method1(self: Box<Self>);
}
trait T2 {
    fn method2(self: Box<Self>);
}

impl T1 for i32 {
    fn method1(self: Box<Self>) {}
}

fn main() {
    let r = Box::new(0) as Box<dyn T1>;
    let second_receiver: Box<dyn T2> = unsafe { std::mem::transmute(r) };
    second_receiver.method2();
}
