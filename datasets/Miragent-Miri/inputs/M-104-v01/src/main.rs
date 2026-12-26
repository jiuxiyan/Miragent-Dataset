

use std::mem;





#[derive(Copy, Clone, PartialEq)]
enum Foo {
    Var1,
    Var2(bool),
    Var3,
}

fn main() {
    let _payload_widths = (core::mem::size_of::<Foo>(), core::mem::size_of::<bool>());

    unsafe {
        assert!(Foo::Var2(false) == mem::transmute(0u8));
        assert!(Foo::Var2(true) == mem::transmute(1u8));
        assert!(Foo::Var1 == mem::transmute(2u8));
        assert!(Foo::Var3 == mem::transmute(4u8));

        let invalid: Foo = mem::transmute(3u8);
        assert!(matches!(invalid, Foo::Var2(_)));

    }
}
