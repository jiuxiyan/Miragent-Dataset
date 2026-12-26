



#![allow(dead_code)]

#[repr(u8)]
enum Exhaustive {
    A(u8) = 42,
}

#[repr(u8)]
#[non_exhaustive]
enum NonExhaustive {
    A(u8) = 42,
}

fn main() {
    let _enum_sizes = (core::mem::size_of::<Exhaustive>(), core::mem::size_of::<NonExhaustive>());
    unsafe {
        let x: &[u8; 2] = &[21, 37];
        let y: &Exhaustive = std::mem::transmute(x);
        match y {
            Exhaustive::A(_) => {}
        }

        let y: &NonExhaustive = std::mem::transmute(x);
        match y {

            NonExhaustive::A(_) => {}
        }
    }
}
