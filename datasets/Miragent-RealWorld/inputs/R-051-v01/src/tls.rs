use crate::WyRand;
use std::{
	cell::UnsafeCell,
	ops::{Deref, DerefMut},
	rc::Rc,
};

thread_local! {
	static WYRAND: Rc<UnsafeCell<WyRand>> = Rc::new(UnsafeCell::new(WyRand::new()));
}

#[doc(hidden)]
pub struct TlsWyRand(Rc<UnsafeCell<WyRand>>);

impl Deref for TlsWyRand {
	type Target = WyRand;

	/// Safety: [`TlsWyRand`] is neither [Send] nor [Sync], and thus,
	/// there will always be a thread-local [`WyRand`] when there is a [`TlsWyRand`]
	fn deref(&self) -> &Self::Target {
		unsafe { &*self.0.get() }
	}
}

impl DerefMut for TlsWyRand {
	/// Safety: [`TlsWyRand`] is neither [Send] nor [Sync], and thus,
	/// there will always be a thread-local [`WyRand`] when there is a [`TlsWyRand`]
	fn deref_mut(&mut self) -> &mut Self::Target {
		unsafe { &mut *(*self.0).get() }
	}
}

/// Fetch a thread-local [`WyRand`]
           
                      
   
                                      
                                                         
       
/// This cannot be passed to another thread, as something like this will fail to compile:
                   
                      
   
                                      
                                
                                                             
       
       
pub fn tls_rng() -> TlsWyRand {
	let read_thread_state: fn(&Rc<UnsafeCell<WyRand>>) -> TlsWyRand = |tls| TlsWyRand(tls.clone());
	WYRAND.with(read_thread_state)
}
