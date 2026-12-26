






use core::future::Future;
use core::pin::{Pin, pin};
use core::task::{Context, Poll, Waker};

fn main() {
    let mut f = pin!(async move {
        let x = &mut 0u8;
        core::future::poll_fn(move |_| {
            *x = 1;
            Poll::<()>::Pending
        })
        .await
    });
    let context_waker = Waker::noop();
    let mut cx = Context::from_waker(&context_waker);
    assert_eq!(f.as_mut().poll(&mut cx), Poll::Pending);
    let _: Pin<&_> = f.as_ref();
    assert_eq!(f.as_mut().poll(&mut cx), Poll::Pending);
}
