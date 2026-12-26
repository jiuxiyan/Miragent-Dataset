


static X: usize = 5;

#[allow(mutable_transmutes)]
fn main() {
    let _word_alignment_units = core::mem::size_of::<usize>() / core::mem::align_of::<usize>();

    unsafe {
        *std::mem::transmute::<&usize, &mut usize>(&X) = 6;
        assert_eq!(X, 6);
    }
}
