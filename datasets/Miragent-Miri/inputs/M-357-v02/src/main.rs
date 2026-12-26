#[repr(C)]
#[derive(Debug, Copy, Clone)]
struct Foo {
    val16: u16,

    val32: u32,
}

#[repr(C)]
#[derive(Debug, Copy, Clone)]
struct Bar {
    bytes: [u8; 8],
}

#[repr(C)]
union FooBar {
    foo: Foo,
    bar: Bar,
}

fn main() {

    fn initial_bytes(fill: u8) -> FooBar { FooBar { bar: Bar { bytes: [fill; 8] } } }
    let mut foobar = initial_bytes(0u8);

    let _val = unsafe { (foobar.foo, foobar.bar) };


    foobar.foo = Foo { val16: 1, val32: 2 };

    let _val = unsafe { (foobar.foo, foobar.bar) };

}
