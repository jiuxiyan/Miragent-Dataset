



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
    unsafe {
        let x: &[u8; 2] = &[21, 37];
        let y: &Exhaustive = std::mem::transmute(x);
        let Exhaustive::A(_) = y;

        let y: &NonExhaustive = std::mem::transmute(x);
        let NonExhaustive::A(_) = y;
    }
}
