// B234 negative probe. Authorized unsafe-entry harness (gate expansion #1, 2026-11-23):
// the only unsafe operations call arrow2's own public `export_array_to_c` and standard
// MaybeUninit init; the harness never hand-rolls pointer arithmetic. The output slot is
// zero-initialized exactly as a C consumer would calloc an ArrowArray per the Arrow C
// Data Interface contract. On arrow2 0.9.1 the derived Clone duplicates
// Ffi_ArrowArray.private_data + release, so two drops run c_release_array ->
// Box::from_raw on the same allocation (double free). On 0.9.2 Clone was removed, so this
// fails to compile (the type-system fix).
use std::sync::Arc;
use arrow2::array::{Array, Int32Array};
use arrow2::ffi::{export_array_to_c, Ffi_ArrowArray};

fn main() {
    let array = Int32Array::from_slice([1, 2, 3]);
    let arc: Arc<dyn Array> = Arc::new(array);
    let mut slot = std::mem::MaybeUninit::<Ffi_ArrowArray>::zeroed();
    // SAFETY: slot is a zero-initialized Ffi_ArrowArray (calloc-equivalent); export fills it.
    unsafe { export_array_to_c(arc, slot.as_mut_ptr()); }
    // SAFETY: slot was initialized by the successful export above.
    let exported = unsafe { slot.assume_init() };
    let duplicate = exported.clone();
    drop(exported);
    drop(duplicate);
    println!("B234_FFI_CLONE_DROP_REACHED");
}
