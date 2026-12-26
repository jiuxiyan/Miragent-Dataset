


use std::mem::MaybeUninit;
use std::ptr::null_mut;
use std::sync::atomic::{AtomicPtr, Ordering};
use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {

    let initial_contents = null_mut::<MaybeUninit<usize>>();
    let pointer = AtomicPtr::new(initial_contents);
    let ptr = EvilSend(&pointer as *const AtomicPtr<MaybeUninit<usize>>);








    unsafe {
        let j1 = spawn(move || {
            let ptr = ptr;



            let pointer = &*ptr.0;
            pointer.store(Box::into_raw(Box::new_uninit()), Ordering::Relaxed);
        });

        let j2 = spawn(move || {
            let ptr = ptr;
            let pointer = &*ptr.0;


            *pointer.load(Ordering::Relaxed)
        });

        j1.join().unwrap();
        j2.join().unwrap();


        drop(Box::from_raw(pointer.load(Ordering::Relaxed)));
    }
}
