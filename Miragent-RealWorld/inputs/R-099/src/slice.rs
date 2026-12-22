                             

                                                                                
                               

                                                                                
                                                                                
                                                                             
   

use crate::{
	access::BitAccess,
	domain::*,
	indices::Indexable,
	order::{
		BitOrder,
		Local,
	},
	pointer::BitPtr,
	store::BitStore,
};

use core::marker::PhantomData;

use either::Either;

                                                                             

                                                                      
                                                                          
                                                                     
                                    

                                                                             
                                                                        

                                                                           
                                                                              
                                                                  

                                                                               
                                                                                
                                                            

       
                       

                             
                             
                    
                                
   

                                   
                                                          
   

                                                                 
                                                                             
                                                                                

       
                       

                              
 
                                                       
                  
                                
                 
 
                       
   

                 

                                                                           
                                                                        
                                            
                                                                           
                                                                              
                    

        

                                                                           
                                                                              
                                                                                
                                             

                                     
                                 
                                       
                                                                      
                                 
   
#[repr(transparent)]
pub struct BitSlice<O = Local, T = usize>
where O: BitOrder, T: BitStore {
	                                                       
	_kind: PhantomData<O>,
	                              
	   
	                                                                       
	          
	_type: PhantomData<T>,
	                                                              
	_elts: [()],
}

impl<O, T> BitSlice<O, T>
where O: BitOrder, T: BitStore {
	                                                                          
	   
	             
	   
	                                
	   
	              
	   
	           
	                           
	   
	                                            
	       
	#[inline]
	pub fn empty<'a>() -> &'a Self {
		BitPtr::empty().into_bitslice()
	}

	                                                                         
	                
	   
	             
	   
	                                    
	   
	              
	   
	           
	                           
	   
	                                                    
	       
	#[inline]
	pub fn empty_mut<'a>() -> &'a mut Self {
		BitPtr::empty().into_bitslice_mut()
	}

	                                                           
	   
	                
	   
	                                                                        
	              
	   
	             
	   
	                                           
	   
	              
	   
	           
	                           
	   
	                     
	                                                               
	                      
	       
	#[inline]
	pub fn from_element(elt: &T) -> &Self {
		unsafe {
			BitPtr::new_unchecked(elt, 0u8.idx(), T::BITS as usize)
		}.into_bitslice()
	}

	                                                        
	   
	                
	   
	                                                                        
	              
	   
	             
	   
	                                           
	   
	              
	   
	           
	                           
	   
	                         
	                                                                           
	                     
	                       
	       
	#[inline]
	pub fn from_element_mut(elt: &mut T) -> &mut Self {
		unsafe {
			BitPtr::new_unchecked(elt, 0u8.idx(), T::BITS as usize)
		}.into_bitslice_mut()
	}

	                                                                             
	                                                                      
	   
	                
	   
	                                                                     
	   
	             
	   
	                                                         
	   
	            
	   
	                                                                          
	                                                                   
	   
	              
	   
	           
	                           
	   
	                        
	                                                          
	                               
	                                       
	                                               
	                                               
	                                               
	                      
	       
	   
	                                             
	pub fn from_slice(slice: &[T]) -> &Self {
		let len = slice.len();
		assert!(
			len <= BitPtr::<T>::MAX_ELTS,
			"BitSlice cannot address {} elements",
			len,
		);
		let bits = len.checked_mul(T::BITS as usize)
			.expect("Bit length out of range");
		BitPtr::new(slice.as_ptr(), 0u8.idx(), bits).into_bitslice()
	}

	                                                                          
	                                                                     
	               
	   
	                
	   
	                                                                     
	   
	             
	   
	                                                         
	   
	            
	   
	                                                                          
	                                                                   
	   
	              
	   
	           
	                           
	   
	                            
	                                                                  
	                                                      
	                     
	                       
	                      
	                                          
	       
	   
	                                             
	#[inline]
	pub fn from_slice_mut(slice: &mut [T]) -> &mut Self {
		Self::from_slice(slice).bitptr().into_bitslice_mut()
	}

	                                             
	   
	                
	   
	                 
	                                                             
	                        
	                                                                       
	   
	            
	   
	                                                              
	   
	              
	   
	           
	                           
	   
	                        
	                                        
	                      
	                      
	                     
	       
	pub fn set(&mut self, index: usize, value: bool) {
		let len = self.len();
		assert!(index < len, "Index out of range: {} >= {}", index, len);
		unsafe { self.set_unchecked(index, value) };
	}

	                                                          
	   
	                                                                   
	                             
	   
	                
	   
	                 
	                                                                     
	                                   
	   
	             
	   
	                                         
	   
	            
	   
	                                                                           
	                                                                       
	                                                                      
	                                                
	   
	                                                                       
	                                                                         
	          
	   
	              
	   
	                                                               
	                                                        
	   
	           
	                           
	   
	                      
	     
	                                                    
	                               
	                                            
	     
	                       
	       
	   
	                        
	pub unsafe fn set_unchecked(&mut self, index: usize, value: bool) {
		let bitptr = self.bitptr();
		let (elt, bit) = bitptr.head().offset(index as isize);
		let data_ptr = bitptr.pointer().a();
		(*data_ptr.offset(elt)).set::<O>(bit, value);
	}

	                                                        
	   
	                                                                          
	                                                             
	                                                                       
	   
	                                                                        
	                                                                             
	                                                                  
	                              
	   
	               
	   
	                                                                         
	                         
	   
	                
	   
	                 
	                                                                      
	   
	             
	   
	                                                                       
	                                                                         
	                                                                          
	                                                                        
	                                 
	   
	            
	   
	                                                      
	   
	              
	   
	           
	                           
	   
	                      
	                                      
	   
	                      
	                       
	                                     
	                     
	       
	   
	                                                              
	   
	           
	                           
	   
	                      
	                                      
	   
	     
	                                              
	                                              
	                     
	                     
	                        
	     
	   
	                                                
	                                               
	       
	   
	                                                                         
	                                                                            
	   
	                                               
	                          
	                                            
	#[deprecated(since = "0.18.0", note = "Use `.get_mut()` instead")]
	#[inline]
	pub fn at<'a, I>(&'a mut self, index: I) -> I::Mut
	where I: BitSliceIndex<'a, O, T> {
		index.index_mut(self)
	}

	                                                                          
	   
	            
	   
	                                                                           
	                                                                           
	                                            
	#[deprecated(since = "0.18.0", note = "Use `.get_unchecked_mut()` instead")]
	#[inline]
	pub unsafe fn at_unchecked<'a, I>(&'a mut self, index: I) -> I::Mut
	where I: BitSliceIndex<'a, O, T> {
		index.get_unchecked_mut(self)
	}

	                                                                            
	             
	   
	            
	   
	                                                                         
	                                                                         
	                                            
	pub unsafe fn split_at_unchecked(&self, mid: usize) -> (&Self, &Self) {
		match mid {
			0 => (BitSlice::empty(), self),
			n if n == self.len() => (self, BitSlice::empty()),
			_ => (self.get_unchecked(.. mid), self.get_unchecked(mid ..)),
		}
	}

	                                                                           
	                      
	   
	            
	   
	                                                                         
	                                                                         
	                                            
	#[inline]
	pub unsafe fn split_at_mut_unchecked(
		&mut self,
		mid: usize,
	) -> (&mut Self, &mut Self) {
		let (head, tail) = self.split_at_unchecked(mid);
		(head.bitptr().into_bitslice_mut(), tail.bitptr().into_bitslice_mut())
	}

	                                                                            
	   
	            
	   
	                                                                          
	                                                        
	#[inline]
	pub unsafe fn swap_unchecked(&mut self, a: usize, b: usize) {
		let bit_a = *self.get_unchecked(a);
		let bit_b = *self.get_unchecked(b);
		self.set_unchecked(a, bit_b);
		self.set_unchecked(b, bit_a);
	}

	                                                                    
	   
	                 
	   
	           
	            
	            
	            
	            
	       
	   
	                
	   
	             
	   
	             
	   
	                                                                         
	           
	   
	              
	   
	           
	                           
	   
	                                     
	                              
	                               
	       
	pub fn all(&self) -> bool {
		match self.bitptr().domain().splat() {
			Either::Right((h, e, t)) => {
				let elt = e.load();
				(*h .. *t).all(|n| elt.get::<O>(n.idx()))
			},
			Either::Left((h, b, t)) => {
				if let Some((h, head)) = h {
					let elt = head.load();
					if !(*h .. T::BITS).all(|n| elt.get::<O>(n.idx())) {
						return false;
					}
				}
				if let Some(body) = b {
					if !body.iter().all(|e| e.load() == T::TRUE) {
						return false;
					}
				}
				if let Some((tail, t)) = t {
					let elt = tail.load();
					if !(0 .. *t).all(|n| elt.get::<O>(n.idx())) {
						return false;
					}
				}
				true
			},
		}
	}

	                                                           
	   
	                 
	   
	           
	            
	            
	            
	            
	       
	   
	                
	   
	             
	   
	             
	   
	                                                                       
	            
	   
	              
	   
	           
	                           
	   
	                                     
	                              
	                               
	       
	pub fn any(&self) -> bool {
		match self.bitptr().domain().splat() {
			Either::Right((h, e, t)) => {
				let elt = e.load();
				(*h .. *t).any(|n| elt.get::<O>(n.idx()))
			},
			Either::Left((h, b, t)) => {
				if let Some((h, head)) = h {
					let elt = head.load();
					if (*h .. T::BITS).any(|n| elt.get::<O>(n.idx())) {
						return true;
					}
				}
				if let Some(body) = b {
					if body.iter().any(|elt| elt.load() != T::FALSE) {
						return true;
					}
				}
				if let Some((tail, t)) = t {
					let elt = tail.load();
					if (0 .. *t).any(|n| elt.get::<O>(n.idx())) {
						return true;
					}
				}
				false
			},
		}
	}

	                                                               
	   
	                 
	   
	           
	            
	            
	            
	            
	       
	   
	                
	   
	            
	   
	             
	   
	                                                 
	   
	              
	   
	           
	                           
	   
	                                     
	                                   
	                                  
	       
	#[inline]
	pub fn not_all(&self) -> bool {
		!self.all()
	}

	                                                                 
	   
	                 
	   
	           
	            
	            
	            
	            
	       
	   
	                
	   
	             
	   
	             
	   
	                                                   
	   
	              
	   
	           
	                           
	   
	                                     
	                                   
	                                  
	       
	#[inline]
	pub fn not_any(&self) -> bool {
		!self.any()
	}

	                                                                         
	                        
	   
	                                                                
	   
	                 
	   
	           
	            
	            
	            
	            
	       
	   
	                
	   
	             
	   
	             
	   
	                                                                       
	            
	   
	              
	   
	           
	                           
	   
	                                             
	                                  
	                                  
	                               
	       
	#[inline]
	pub fn some(&self) -> bool {
		self.any() && self.not_all()
	}

	                                      
	   
	                
	   
	             
	   
	             
	   
	                                                
	   
	              
	   
	           
	                           
	   
	                                             
	                                      
	       
	pub fn count_ones(&self) -> usize {
		match self.bitptr().domain().splat() {
			Either::Right((h, e, t)) => {
				let elt = e.load();
				(*h .. *t).filter(|n| elt.get::<O>(n.idx())).count()
			},
			Either::Left((h, b, t)) => {
				let mut out = 0usize;
				if let Some((h, head)) = h {
					let elt = head.load();
					out += (*h .. T::BITS)
						.filter(|n| elt.get::<O>(n.idx()))
						.count();
				}
				if let Some(body) = b {
					out += body.iter()
						.map(BitAccess::load)
						.map(T::count_ones)
						.sum::<usize>();
				}
				if let Some((tail, t)) = t {
					let elt = tail.load();
					out += (0 .. *t)
						.filter(|n| elt.get::<O>(n.idx()))
						.count();
				}
				out
			},
		}
	}

	                                     
	   
	                
	   
	             
	   
	             
	   
	                                               
	   
	              
	   
	           
	                           
	   
	                                             
	                                      
	       
	pub fn count_zeros(&self) -> usize {
		self.len() - self.count_ones()
	}

	                                         
	   
	                
	   
	                 
	                                                                        
	   
	              
	   
	           
	                           
	   
	                      
	                                      
	                               
	                                              
	                                
	                                              
	                             
	                                              
	       
	pub fn set_all(&mut self, value: bool) {
		match self.bitptr().domain().splat() {
			Either::Right((h, e, t)) => {
				for n in *h .. *t {
					e.set::<O>(n.idx(), value);
				}
			},
			Either::Left((h, b, t)) => {
				if let Some((h, head)) = h {
					for n in *h .. T::BITS {
						head.set::<O>(n.idx(), value);
					}
				}
				if let Some(body) = b {
					for elt in body {
						elt.store(if value { T::TRUE } else { T::FALSE });
					}
				}
				if let Some((tail, t)) = t {
					for n in 0 .. *t {
						tail.set::<O>(n.idx(), value);
					}
				}
			},
		}
	}

	                                                 
	   
	                                                                           
	                                                                            
	                                                                        
	               
	   
	                
	   
	                 
	                                                                           
	                                                                          
	                                                        
	   
	              
	   
	           
	                           
	   
	                      
	     
	                                       
	                                             
	     
	                                 
	       
	pub fn for_each<F>(&mut self, func: F)
	where F: Fn(usize, bool) -> bool {
		for idx in 0 .. self.len() {
			unsafe {
				let tmp = *self.get_unchecked(idx);
				let new = func(idx, tmp);
				self.set_unchecked(idx, new);
			}
		}
	}

	                                                                             
	   
	                                                                           
	                                                                           
	                                                              
	                           
	   
	                
	   
	                                                                         
	                           
	                                                                            
	                                                                
	   
	            
	   
	                                   
	   
	             
	   
	                                                                         
	                                                                    
	                                        
	   
	           
	            
	                                                      
	            
	                                          
	       
	   
	              
	   
	           
	                           
	   
	                              
	                              
	                           
	                                             
	                                         
	                                                      
	               
	                                 
	       
	   
	                       
	   
	                                                                  
	                                                                       
	                                                                           
	                                                                   
	                                                   
	   
	                                                                            
	                                   
	   
	                                                                          
	pub fn add_assign_reverse<I>(&mut self, addend: I) -> bool
	where I: IntoIterator<Item=bool> {
		                                                   
		let mut c = false;
		let len = self.len();
		let zero = core::iter::repeat(false);
		for (i, b) in addend.into_iter().chain(zero).enumerate().take(len) {
			                                                         
			c = unsafe {
				let a = *self.get_unchecked(i);
				let (y, z) = crate::rca1(a, b, c);
				                             
				self.set_unchecked(i, y);
				                       
				z
			};
		}
		c
	}

	                                                                    
	             
	   
	                                                                       
	                                     
	   
	                
	   
	             
	   
	             
	   
	                                                                     
	   
	              
	   
	           
	                           
	   
	                        
	                                  
	   
	                               
	             
	                                  
	                    
	                         
	       
	pub fn as_slice(&self) -> &[T] {
		&* unsafe { BitAccess::as_slice_mut(match self.bitptr().domain() {
			| BitDomain::Empty
			| BitDomain::Minor(_, _, _) => &[],
			| BitDomain::PartialHead(_, _, body)
			| BitDomain::PartialTail(body, _, _)
			| BitDomain::Major(_, _, body, _, _)
			| BitDomain::Spanning(body) => body,
		}) }
	}

	                                  
	   
	                                                                       
	                                     
	   
	              
	   
	           
	                           
	   
	                            
	                                      
	                                    
	                
	     
	                                          
	       
	pub fn as_mut_slice(&mut self) -> &mut [T] {
		unsafe { BitAccess::as_slice_mut(match self.bitptr().domain() {
			| BitDomain::Empty
			| BitDomain::Minor(_, _, _) => &[],
			| BitDomain::PartialHead(_, _, body)
			| BitDomain::PartialTail(body, _, _)
			| BitDomain::Major(_, _, body, _, _)
			| BitDomain::Spanning(body) => body,
		}) }
	}

	                                                                        
	   
	                                                                          
	                                                     
	   
	                
	   
	             
	   
	             
	   
	                                                             
	                                                                         
	#[inline]
	pub fn as_total_slice(&self) -> &[T::Access] {
		self.bitptr().as_access_slice()
	}

	                                              
	   
	                
	   
	             
	   
	             
	   
	                                                 
	   
	                                             
	#[inline]
	pub(crate) fn bitptr(&self) -> BitPtr<T> {
		BitPtr::from_bitslice(self)
	}

	                                                       
	   
	                
	   
	                 
	                                                
	                                                              
	   
	            
	   
	                                                                    
	            
	#[inline]
	pub(crate) unsafe fn copy_unchecked(&mut self, from: usize, to: usize) {
		self.set_unchecked(to, *self.get_unchecked(from));
	}
}

                                                             

              

                                                                       
                                                       
   
pub trait AsBits {
	                                                       
	type Store: BitStore;

	                                                
	   
	                     
	   
	                                                                        
	   
	                
	   
	             
	   
	             
	   
	                                                                           
	                                                  
	   
	              
	   
	           
	                           
	   
	                  
	                                  
	                     
	       
	fn bits<O>(&self) -> &BitSlice<O, Self::Store>
	where O: BitOrder;

	                                                        
	   
	                     
	   
	                                                                        
	   
	                
	   
	                 
	   
	             
	   
	                                                                           
	                                                  
	   
	              
	   
	           
	                           
	   
	                      
	                                      
	                     
	                        
	                      
	       
	fn bits_mut<O>(&mut self) -> &mut BitSlice<O, Self::Store>
	where O: BitOrder;
}

impl<T> AsBits for T
where T: BitStore {
	type Store = T;
	fn bits<O>(&self) -> &BitSlice<O, T>
	where O: BitOrder {
		BitSlice::from_element(self)
	}

	fn bits_mut<O>(&mut self) -> &mut BitSlice<O, T>
	where O: BitOrder {
		BitSlice::from_element_mut(self)
	}
}

impl<T> AsBits for [T]
where T: BitStore {
	type Store = T;
	fn bits<O>(&self) -> &BitSlice<O, T>
	where O: BitOrder {
		BitSlice::from_slice(self)
	}

	fn bits_mut<O>(&mut self) -> &mut BitSlice<O, T>
	where O: BitOrder {
		BitSlice::from_slice_mut(self)
	}
}

macro_rules! impl_bits_for {
	($( $n:expr ),* ) => { $(
		impl<T> AsBits for [T; $n]
		where T: BitStore {
			type Store = T;
			fn bits<O>(&self) -> &BitSlice<O, T>
			where O: BitOrder {
				BitSlice::from_slice(self)
			}
			fn bits_mut<O>(&mut self) -> &mut BitSlice<O, T>
			where O: BitOrder {
				BitSlice::from_slice_mut(self)
			}
		}
	)* };
}

impl_bits_for![
	0, 1, 2, 3, 4, 5, 6, 7,
	8, 9, 10, 11, 12, 13, 14, 15,
	16, 17, 18, 19, 20, 21, 22, 23,
	24, 25, 26, 27, 28, 29, 30, 31,
	32
];

mod api;
pub(crate) mod iter;
mod ops;
mod proxy;
mod traits;

                                                

pub use self::api::*;
pub use self::iter::*;
pub use self::proxy::*;

            
          
