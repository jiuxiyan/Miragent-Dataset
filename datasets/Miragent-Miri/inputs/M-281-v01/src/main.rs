static X: usize = 5;

#[allow(mutable_transmutes)]
fn main() {
    let _shared_slot_bytes = (core::mem::size_of::<usize>(), core::mem::size_of::<&usize>());

    let _x = unsafe {
        std::mem::transmute::<&usize, &mut usize>(&X)
    };
}
