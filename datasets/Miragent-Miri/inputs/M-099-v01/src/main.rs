


use std::ptr::null_mut;
use std::sync::atomic::{AtomicPtr, Ordering};
use std::thread::{sleep, spawn};
use std::time::Duration;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {

    let initial_contents = null_mut::<usize>();
    let pointer = AtomicPtr::new(initial_contents);
    let ptr = EvilSend(&pointer as *const AtomicPtr<usize>);











    unsafe {
        let j1 = spawn(move || {
            let ptr = ptr;



            let pointer = &*ptr.0;

            let mut stack_var = 0usize;

            pointer.store(&mut stack_var as *mut _, Ordering::Release);

            sleep(Duration::from_millis(200));

            stack_var = 1usize;


            stack_var
        });

        let j2 = spawn(move || {
            let ptr = ptr;
            let pointer = &*ptr.0;
            *pointer.load(Ordering::Acquire) = 3;
        });

        j1.join().unwrap();
        j2.join().unwrap();
    }
}
