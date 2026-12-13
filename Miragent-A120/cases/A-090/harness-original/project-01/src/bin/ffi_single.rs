// B234 legal control: export one Ffi_ArrowArray into a zero-initialized slot and drop it
// exactly once (the correct C data-interface teardown). No Clone, so private_data is
// reclaimed a single time. Must be Miri-clean rc0 on BOTH endpoints, isolating Clone
// duplication as the defect rather than the FFI export/drop path itself.
use std::sync::Arc;
use arrow2::array::{Array, Int32Array};
use arrow2::ffi::{export_array_to_c, Ffi_ArrowArray};

fn main() {
    let array = Int32Array::from_slice([10, 20]);
    let arc: Arc<dyn Array> = Arc::new(array);
    let mut slot = std::mem::MaybeUninit::<Ffi_ArrowArray>::zeroed();
    // SAFETY: slot is a zero-initialized Ffi_ArrowArray (calloc-equivalent); export fills it.
    unsafe { export_array_to_c(arc, slot.as_mut_ptr()); }
    // SAFETY: slot was initialized by the successful export above.
    let exported = unsafe { slot.assume_init() };
    drop(exported);
    println!("B234_FFI_SINGLE_DROP_CLEAN");
}
