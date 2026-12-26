                                                                           

use super::*;

use crate::{
	order::BitOrder,
	pointer::BitPtr,
	store::BitStore,
};

use alloc::{
	boxed::Box,
	vec::Vec,
};

use core::{
	cmp,
	hint::unreachable_unchecked,
	ops::RangeBounds,
	ptr::NonNull,
};

impl<O, T> BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                           
	   
	                                                                   
	   
	           
	                             
	                                                     
	       
	#[inline]
	pub             fn new() -> Self {
		Self::with_capacity(0)
	}

	                                                                       
	   
	                                                                    
	                                                                   
	   
	                                                                     
	                                                                      
	                                                                  
	                                  
	   
	                                                             
	pub fn with_capacity(capacity: usize) -> Self {
		                                                                    
		             
		let (elts, _) = 0u8.idx::<T>().span(capacity);
		                                                       
		let v = Vec::with_capacity(elts);
		let (ptr, cap) = (v.as_ptr(), v.capacity());
		                                
		mem::forget(v);
		Self {
			_order: PhantomData,
			pointer: BitPtr::uninhabited(ptr),
			capacity: cap,
		}
	}

	                                                                        
	   
	              
	   
	           
	                             
	                                                              
	                                  
	#[inline]
	pub fn capacity(&self) -> usize {
		self.capacity
			.checked_mul(T::BITS as usize)
			.expect("Vector capacity overflow")
	}

	                                                                           
	                                                                            
	                                                                         
	                                                                           
	                                   
	   
	            
	   
	                                                                 
	   
	              
	   
	           
	                             
	                            
	                   
	                                 
	       
	pub fn reserve(&mut self, additional: usize) {
		let newlen = self.len() + additional;
		assert!(
			newlen <= BitPtr::<T>::MAX_BITS,
			"Capacity overflow: {} exceeds {}",
			newlen,
			BitPtr::<T>::MAX_BITS,
		);
		let (total_elts, _) = self.pointer.head().span(newlen);
		if let Some(extra) = total_elts.checked_sub(self.pointer.elements()) {
			self.with_vec(|v| v.reserve(extra));
		}
	}

	                                                                          
	                                                                        
	                                                                        
	                                                       
	   
	                                                                      
	                                                                        
	                                                                
	   
	            
	   
	                                                                 
	   
	              
	   
	           
	                             
	                            
	                         
	                                 
	       
	pub fn reserve_exact(&mut self, additional: usize) {
		let newlen = self.len() + additional;
		assert!(
			newlen <= BitPtr::<T>::MAX_BITS,
			"Capacity overflow: {} exceeds {}",
			newlen,
			BitPtr::<T>::MAX_BITS,
		);
		let (total_elts, _) = self.pointer.head().span(newlen);
		let extra = total_elts - self.capacity;
		self.with_vec(|v| v.reserve_exact(extra));
	}

	                                                           
	   
	                                                                          
	                                                                            
	   
	              
	   
	           
	                             
	                                                                 
	                                                   
	                                 
	                       
	                                
	       
	#[inline]
	pub fn shrink_to_fit(&mut self) {
		self.with_vec(Vec::shrink_to_fit);
	}

	                                              
	   
	                                                 
	   
	                                                                       
	                            
	   
	              
	   
	           
	                             
	                              
	   
	                                      
	       
	   
	                                   
	   
	           
	                             
	                                                            
	                                                   
	   
	                                  
	                                      
	                                                                         
	                                                         
	                                
	       
	   
	                                                 
	                                                                     
	                                                        
	#[inline]
	pub fn into_boxed_slice(self) -> Box<[T]> {
		self.into_vec().into_boxed_slice()
	}

	                                                                            
	   
	                                                                       
	           
	   
	                                                                           
	                                      
	   
	                                                                        
	           
	   
	              
	   
	                                             
	   
	           
	                             
	                                        
	                   
	                                  
	       
	   
	                                                                          
	           
	   
	           
	                             
	                               
	                    
	                                  
	       
	   
	                                                                     
	   
	           
	                             
	                               
	                   
	                           
	       
	#[inline]
	pub fn truncate(&mut self, len: usize) {
		if len < self.len() {
			unsafe { self.set_len(len) }
		}
	}

	                                                           
	   
	                                                                           
	                                                                   
	   
	              
	   
	           
	                             
	                               
	                               
	                                                   
	                                                 
	       
	       
	   
	                                                                         
	#[inline]
	pub fn as_slice(&self) -> &[T] {
		self.pointer.as_slice()
	}

	                                                  
	   
	                                                                     
	                                                                    
	            
	   
	              
	   
	           
	                             
	                               
	                              
	                                               
	                                                                  
	       
	       
	   
	                                                                                 
	#[inline]
	pub fn as_mut_slice(&mut self) -> &mut [T] {
		self.pointer.as_mut_slice()
	}

	                                                 
	   
	                                                                   
	                                                                            
	                                                                   
	                                         
	   
	            
	   
	                                                             
	                                                                         
	   
	              
	   
	                                                                           
	                                                      
	   
	           
	                             
	                                                           
	                           
	                              
	                             
	       
	   
	                                                                           
	                                                                      
	             
	pub unsafe fn set_len(&mut self, new_len: usize) {
		assert!(
			new_len <= BitPtr::<T>::MAX_BITS,
			"Capacity overflow: {} overflows maximum length {}",
			new_len,
			BitPtr::<T>::MAX_BITS,
		);
		let cap = self.capacity();
		assert!(
			new_len <= cap,
			"Capacity overflow: {} overflows allocation size {}",
			new_len,
			cap,
		);
		self.pointer.set_len(new_len);
	}

	                                                 
	   
	                                                              
	   
	                                                 
	   
	            
	   
	                                       
	   
	              
	   
	           
	                             
	                                        
	   
	                                
	                                        
	   
	                               
	                                     
	       
	pub fn swap_remove(&mut self, index: usize) -> bool {
		let len = self.len();
		assert!(len != 0, "Empty vectors cannot remove");
		assert!(index < len, "Index {} out of bounds: {}", index, len);
		self.swap(index, len - 1);
		self.pop().unwrap_or_else(|| unsafe { unreachable_unchecked() })
	}

	                                                                          
	                          
	   
	            
	   
	                            
	   
	              
	   
	           
	                             
	                                        
	                        
	                                              
	                       
	                                                 
	       
	pub fn insert(&mut self, index: usize, value: bool) {
		let len = self.len();
		assert!(index <= len, "Index {} is out of bounds: {}", index, len);
		self.push(value);
		unsafe { self.get_unchecked_mut(index ..) }.rotate_right(1);
	}

	                                                                      
	                                           
	   
	            
	   
	                                       
	   
	              
	   
	           
	                             
	                                        
	                           
	                                        
	       
	pub fn remove(&mut self, index: usize) -> bool {
		let len = self.len();
		assert!(len != 0, "Empty vectors cannot remove");
		assert!(index < len, "Index {} is out of bounds: {}", index, len);
		unsafe {
			self.get_unchecked_mut(index ..).rotate_left(1);
			self.pop().unwrap_or_else(|| unreachable_unchecked())
		}
	}

	                                                  
	   
	                                                                       
	                                                                           
	                                                 
	   
	                     
	   
	                                                                        
	                                                                            
	                                                                            
	                                                                            
	                                                                         
	   
	              
	   
	           
	                             
	                                           
	                        
	                                     
	       
	   
	                                                                         
	pub fn retain<F>(&mut self, mut pred: F)
	where F: FnMut(usize, bool) -> bool {
		for n in (0 .. self.len()).rev() {
			if !pred(n, self[n]) {
				self.remove(n);
			}
		}
	}

	                                            
	   
	                                                                
	   
	            
	   
	                                                                       
	                                              
	   
	              
	   
	           
	                             
	                                       
	                           
	                  
	                            
	                   
	       
	pub fn push(&mut self, value: bool) {
		let len = self.len();
		assert!(
			len <= BitPtr::<T>::MAX_BITS,
			"Capacity overflow: {} >= {}",
			len,
			BitPtr::<T>::MAX_BITS,
		);
		                                                                      
		                               
		if self.is_empty() || *self.pointer.tail() == T::BITS {
			self.with_vec(|v| v.push(T::FALSE));
		}
		                                                                    
		                                
		unsafe {
			self.pointer.set_len(len + 1);
			self.set_unchecked(len, value);
		}
	}

	                                                                          
	             
	   
	              
	   
	           
	                             
	                                       
	                           
	                  
	                            
	                   
	   
	                               
	                           
	                                
	       
	pub fn pop(&mut self) -> Option<bool> {
		self.len().checked_sub(1).map(|new_len| unsafe {
			let out = *self.get_unchecked(new_len);
			self.set_len(new_len);
			out
		})
	}

	                                                                         
	   
	            
	   
	                                                        
	                            
	   
	              
	   
	           
	                             
	                                 
	                                 
	                         
	                              
	                     
	                            
	       
	#[inline]
	pub fn append<D, U>(&mut self, other: &mut BitVec<D, U>)
	where D: BitOrder, U: BitStore {
		self.extend(other.iter().copied());
		other.clear();
	}

	                                                                         
	                                       
	   
	           
	   
	                                                                          
	                                       
	                                                                         
	                               
	   
	            
	   
	                                                                            
	                                                   
	   
	              
	   
	           
	                             
	                                              
	                            
	                                 
	                   
	     
	                          
	                            
	       
	pub fn drain<R>(&mut self, range: R) -> Drain<O, T>
	where R: RangeBounds<usize> {
		use core::ops::Bound::*;
		let len = self.len();
		let from = match range.start_bound() {
			Included(&n) => n,
			Excluded(&n) => n + 1,
			Unbounded    => 0,
		};
		                                            
		let upto = match range.end_bound() {
			Included(&n) => n + 1,
			Excluded(&n) => n,
			Unbounded    => len,
		};
		assert!(from <= upto, "The drain start must be below the drain end");
		assert!(upto <= len, "The drain end must be within the vector bounds");

		unsafe {
			let ranging: &BitSlice<O, T> = self.as_bitslice()[from..upto]
				                                            
				.bitptr()
				.into_bitslice();
			self.set_len(from);

			Drain {
				bitvec: NonNull::from(self),
				iter: ranging.iter(),
				tail_start: upto,
				tail_len: len - upto,
			}
		}
	}

	                                           
	   
	                                                                        
	           
	   
	              
	   
	           
	                             
	                                
	                             
	                                   
	               
	                           
	       
	   
	                                                                        
	                                                                          
	                                                                  
	pub fn clear(&mut self) {
		unsafe { self.set_len(0) }
	}

	                                                      
	   
	                                                                         
	                                                          
	   
	                                                     
	   
	            
	   
	                         
	   
	              
	   
	           
	                             
	                                            
	                               
	                                      
	                                      
	       
	pub fn split_off(&mut self, at: usize) -> Self {
		let len = self.len();
		assert!(at <= len, "Index out of bounds: {} is beyond {}", at, len);
		match at {
			0 => mem::replace(self, Self::new()),
			n if n == len => Self::new(),
			_ => {
				let out = self[at ..].to_owned();
				self.truncate(at);
				out
			},
		}
	}

	                                                                      
	   
	                                                                       
	                                                                           
	                                                                           
	                                          
	   
	                                                                      
	   
	                                                                             
	                                                                          
	                                                      
	                                                  
	   
	              
	   
	           
	                             
	                                  
	                                        
	                                           
	   
	                           
	                  
	                                                
	                                        
	       
	   
	                                                                   
	                                                                         
	                                                                                                     
	                              
	pub fn resize_with<F>(&mut self, new_len: usize, mut f: F)
	where F: FnMut() -> bool {
		let len = self.len();
		match new_len.cmp(&len) {
			cmp::Ordering::Less => self.truncate(new_len),
			cmp::Ordering::Greater => {
				let diff = new_len - len;
				self.reserve(diff);
				for _ in 0 .. (new_len - len) {
					self.push(f());
				}
			},
			cmp::Ordering::Equal => {},
		}
	}

	                                                                      
	   
	                                                                       
	                                                                           
	                                                         
	   
	              
	   
	           
	                             
	                               
	                       
	                                                    
	                        
	                                           
	       
	pub fn resize(&mut self, new_len: usize, value: bool) {
		let len = self.len();
		match new_len.cmp(&len) {
			cmp::Ordering::Less => self.truncate(new_len),
			cmp::Ordering::Greater => {
				let diff = new_len - len;
				self.reserve(diff);
				unsafe { self.set_len(new_len); }
				self[len ..].set_all(value);
			},
			cmp::Ordering::Equal => {},
		}
	}

	                                                               
	   
	                                                                          
	                                                                 
	   
	                                                                       
	                                                                      
	                                                                     
	               
	   
	              
	   
	           
	                             
	                            
	                                                
	                                                       
	       
	   
	                              
	pub fn extend_from_slice<D, U>(&mut self, other: &BitSlice<D, U>)
	where D: BitOrder, U: BitStore {
		let len = self.len();
		let olen = other.len();
		self.reserve(olen);
		unsafe { self.set_len(len + olen); }
		self[len ..].clone_from_slice(other)
	}

	                                                                        
	                                                                        
	                                                                        
	   
	           
	   
	                                                                     
	                                                             
	                                                                         
	                                
	                                                                           
	                        
	                          
	                                                                  
	                                                                     
	                                                       
	   
	                                                                       
	             
	   
	            
	   
	                                                                            
	                                                   
	   
	              
	   
	                                                                          
	                                                  
	   
	           
	                             
	                               
	                            
	   
	                                                       
	                           
	                   
	                                                    
	       
	pub fn splice<R, I>(
		&mut self,
		range: R,
		replace_with: I,
	) -> Splice<O, T, <I as IntoIterator>::IntoIter>
	where I: IntoIterator<Item=bool>, R: RangeBounds<usize> {
		Splice {
			drain: self.drain(range),
			splice: replace_with.into_iter(),
		}
	}
}
