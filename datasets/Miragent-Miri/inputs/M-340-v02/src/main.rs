







struct Foo(u64);
impl Foo {
    fn add(&mut self, n: u64) -> u64 {

        self.0 + n
    }
}

fn main() {
    let mut instance = Foo(0);
    let alias = &mut instance.0 as *mut u64;
    let res = instance.add(unsafe {


        *alias = 42;
        0
    });



    assert_eq!(res, 42);
}
