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

    let mut foobar = FooBar { bar: Bar { bytes: [0u8; 8] } };

    let _val = unsafe { (foobar.foo, foobar.bar) };


    let replacement_record = Foo { val16: 1, val32: 2 };
    foobar.foo = replacement_record;

    let _val = unsafe { (foobar.foo, foobar.bar) };

}
