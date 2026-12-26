                      

                                                                       
                                                                    

                                                                               
                       
   

#![cfg(feature = "alloc")]

use crate::{
	access::BitAccess,
	boxed::BitBox,
	indices::Indexable,
	order::{
		BitOrder,
		Local,
	},
	pointer::BitPtr,
	slice::BitSlice,
	store::BitStore,
};

use alloc::{
	borrow::ToOwned,
	vec::Vec,
};

use core::{
	marker::PhantomData,
	mem,
};

                                                                              

                                                                               
                  

          

       
                       

                                   
               
              

                        
                         

                                 
                        

                
                        

                                                 
                 
                      
 
                                    
   

                                                                         

       
                       

                                 
               
                                       
   

                                                                                
                                                                               
                                                      

       
                       

                        
                                                                     

                                                       
                                                
                      
   

                                        

       
                       
                                      

                  
                 
                 

                                   
                              
                      
 
   

          

                                                                             
                                                      

       
                       

                             
                                                 
   

                                                                                 
                                             

                    
                       

                             
                                        
   

                                                                             
         

         

                                                                                
                              

       
                       
                                    
                
 

                       
                   

                        
                                
                        
   

                                                                                
                                                                                
                        

                           

                                                                            
                                                                            
                                                                                
                                                                      
                                                                    
            

                                                                              
                                                                                
                                                                            
                                                                         
                                                                        
                                                                                
                

            

                                                                            
                                                                            
                                                                              
     

                                                                             
                                                                            
                                                                              
                                                                              
                                                            

                                                                              
                                                                                
                                                                                
                                                                     

                                                                                   
                                           

                                                                         
                                                                               
                                                                              
                       

                                                                              
               

                                                                            
                                                                          
                                                                            
                                                                       

          

                                                                              
                                                                                
                                                                              
                                                                               
                                                                              
                                                                           
                                                                         
                                                                           
                                                                                 
                                                            

                 

                                                                               
                                                                                
                                            
                                                                              
                                                                            
                                

        

                                                                              
                                                                     
                                                                            
                                          

                                           
                                                
                                          
                                          
                                                                    
                                                                          
                                                                 
                                 
                                                
                    
                                        
                                                                 
                                                                  
   
#[repr(C)]
pub struct BitVec<O = Local, T = usize>
where O: BitOrder, T: BitStore {
	                                                                
	_order: PhantomData<O>,
	                                        
	pointer: BitPtr<T>,
	                                                       
	capacity: usize,
}

impl<O, T> BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                                           
	   
	                                                                            
	                                                           
	   
	                
	   
	                                                                         
	                                                                 
	   
	             
	   
	                                                      
	pub fn repeat(bit: bool, len: usize) -> Self {
		let mut out = Self::with_capacity(len);
		unsafe { out.set_len(len); }
		out.set_elements(if bit { T::TRUE } else { T::FALSE });
		out
	}

	                                                
	   
	                                                                            
	   
	                
	   
	                                
	   
	             
	   
	                                         
	   
	              
	   
	           
	                           
	   
	                                                 
	                                   
	       
	#[inline]
	pub fn from_element(elt: T) -> Self {
		let mut v = Vec::with_capacity(1);
		v.push(elt);
		Self::from_vec(v)
	}

	                                                   
	   
	                                                       
	   
	                
	   
	                                                                 
	   
	             
	   
	                                                
	   
	              
	   
	           
	                           
	   
	                      
	                                                      
	                   
	                   
	                    
	                    
	       
	#[inline]
	pub fn from_slice(slice: &[T]) -> Self {
		Self::from_vec(slice.to_owned())
	}

	                                                             
	   
	                
	   
	                                                         
	   
	             
	   
	                                                    
	   
	            
	   
	                                                                    
	             
	   
	              
	   
	           
	                           
	   
	                                                            
	               
	                                                 
	                         
	      
	       
	pub fn from_vec(vec: Vec<T>) -> Self {
		let len = vec.len();
		assert!(
			len <= BitPtr::<T>::MAX_ELTS,
			"Vector length {} overflows {}",
			len,
			BitPtr::<T>::MAX_ELTS,
		);
		let bs = BitSlice::<O, T>::from_slice(&vec[..]);
		let pointer = bs.bitptr();
		let capacity = vec.capacity();
		mem::forget(vec);
		Self {
			_order: PhantomData,
			pointer,
			capacity,
		}
	}

	                                         
	   
	                                                                          
	                                                              
	                                                                           
	                                                                          
	                                          
	   
	                                                                          
	                                      
	   
	                                                                            
	                                                           
	   
	                                                                             
	                                                
	   
	                
	   
	                                                                          
	                                                                     
	   
	             
	   
	                                                            
	   
	              
	   
	           
	                           
	   
	                                      
	                                       
	                             
	                       
	       
	   
	                                          
	pub fn from_bitslice(slice: &BitSlice<O, T>) -> Self {
		let mut pointer = slice.bitptr();
		let source = pointer.as_access_slice();

		                                                               
		let mut v = Vec::with_capacity(source.len());

		                                                                      
		                                                   
		source.iter().for_each(|elt| v.push(elt.load()));

		                                                                     
                                                                     
                                                                           
    
		unsafe { pointer.set_pointer(v.as_ptr() as *const T); }

		let capacity = v.capacity();
		mem::forget(v);
		Self {
			_order: PhantomData,
			pointer,
			capacity,
		}
	}

	                                                                   
	   
	                                     
	   
	                
	   
	                                       
	   
	             
	   
	                                                                
	   
	              
	   
	           
	                           
	   
	                                                        
	                            
	                       
	       
	pub fn from_boxed_bitslice(slice: BitBox<O, T>) -> Self {
		let bitptr = slice.bitptr();
		mem::forget(slice);
		unsafe { Self::from_raw_parts(bitptr, bitptr.elements()) }
	}

	                                                                        
	   
	                
	   
	                                        
	                                                                      
	   
	             
	   
	                                             
	   
	            
	   
	                                                                              
	            
	   
	                                                                          
	           
	                                                                             
	                              
	                                                                       
	                                   
	                                                                     
	                                                                
	   
	                                                                             
	                                                                          
	                                                                          
	                                                                 
	               
	   
	                                                                
	                                                                       
	                                                                         
	                                            
	#[inline]
	pub unsafe fn from_raw_parts(pointer: BitPtr<T>, capacity: usize) -> Self {
		Self {
			_order: PhantomData,
			pointer,
			capacity,
		}
	}

	                                                       
	   
	                           
	   
	                
	   
	             
	   
	             
	   
	                                 
	   
	              
	   
	           
	                           
	   
	                                 
	                              
	       
	#[inline]
	pub fn as_bitslice(&self) -> &BitSlice<O, T> {
		self.pointer.into_bitslice()
	}

	                                                               
	   
	                               
	   
	                
	   
	                 
	   
	             
	   
	                                         
	   
	              
	   
	           
	                           
	   
	                                     
	                                  
	       
	#[inline]
	pub fn as_mut_bitslice(&mut self) -> &mut BitSlice<O, T> {
		self.pointer.into_bitslice_mut()
	}

	                                                     
	   
	                                                                            
	                                                                        
	                                                                            
	                             
	   
	                                                                          
	                                                                          
	                                                                        
	              
	   
	                
	   
	                 
	                                                                          
	                  
	   
	              
	   
	           
	                           
	   
	                                           
	                                                                         
	                                                     
	                                    
	                          
	                                             
	       
	#[inline]
	pub fn set_elements(&mut self, element: T) {
		self.as_mut_slice().iter_mut().for_each(|elt| *elt = element);
	}

	                                                                             
	   
	                                                                      
	                                                               
	   
	                                                                         
	                                                                      
	                                                                          
	                                                                        
	   
	                                                                            
	                         
	   
	                
	   
	            
	                                                                          
	                                 
	   
	             
	   
	                                          
	   
	              
	   
	           
	                           
	   
	                                
	                                
	                             
	                                          
	       
	pub fn add_reverse<I>(mut self, addend: I) -> Self
	where I: IntoIterator<Item=bool> {
		self.add_assign_reverse(addend);
		self
	}

	                                                                             
	   
	                                                                      
	                                                               
	   
	                                                                         
	                                                                      
	                                                                          
	                                                                        
	   
	                                                                            
	                         
	   
	                
	   
	                 
	                                                                          
	                                 
	   
	             
	   
	                                                                        
	                              
	   
	              
	   
	           
	                           
	   
	                                    
	                                    
	                                            
	                                          
	       
	pub fn add_assign_reverse<I>(&mut self, addend: I)
	where I: IntoIterator<Item=bool> {
		                                    
		let mut addend = addend.into_iter().fuse();
		                                                                       
		                                                                        
		                                                            
		let mut c = self.as_mut_bitslice().add_assign_reverse(addend.by_ref());
		                                                                     
		            
		match IntoIterator::into_iter(addend) {
		    mut pending_items => while let Some(b) = Iterator::next(&mut pending_items) {
    			let (y, z) = crate::rca1(false, b, c);
    			self.push(y);
    			c = z;
    		},
		}
		if c {
			self.push(true);
		}
	}

	                                                                     
	             
	   
	                
	   
	            
	   
	             
	   
	                                                                          
	                                  
	   
	                                                                           
	                           
	pub fn change_order<P>(self) -> BitVec<P, T>
	where P: BitOrder {
		let (bp, cap) = (self.pointer, self.capacity);
		mem::forget(self);
		unsafe { BitVec::from_raw_parts(bp, cap) }
	}

	                                                         
	   
	                
	   
	            
	   
	             
	   
	                                                
	pub fn into_boxed_bitslice(self) -> BitBox<O, T> {
		let pointer = self.pointer;
		                                                         
		mem::forget(self.into_boxed_slice());
		unsafe { BitBox::from_raw(pointer.as_mut_ptr()) }
	}

	                                            
	   
	                
	   
	            
	   
	             
	   
	                                             
	pub fn into_vec(self) -> Vec<T> {
		let slice = self.pointer.as_mut_slice();
		let out = unsafe {
			Vec::from_raw_parts(slice.as_mut_ptr(), slice.len(), self.capacity)
		};
		mem::forget(self);
		out
	}

	                                                                           
	                 
	   
	           
	   
	                                                                         
	                                                                        
	                                                   
	   
	                                                                           
	                                                                       
	                                                                
	   
	                                                                         
	                                                   
	   
	              
	   
	           
	                           
	   
	                                                               
	                             
	                                
	                            
	                                       
	                     
	                                       
	       
	pub fn force_align(&mut self) {
		let (_, head, bits) = self.pointer.raw_parts();
		let head = *head as usize;
		if head == 0 {
			return;
		}
		let tail = head + bits;
		unsafe {
			self.pointer.set_head(0.idx());
			self.pointer.set_len(tail);
			for (to, from) in (head .. tail).enumerate() {
				self.copy_unchecked(from, to);
			}
			self.pointer.set_len(bits);
		}
	}

	                                                                          
	   
	                                                                           
	                                                                      
	                                                      
	   
	                
	   
	                 
	                                                                        
	                                    
	   
	                     
	   
	                                                                     
	                                                             
	   
	                                                                
	fn with_vec<F, R>(&mut self, func: F) -> R
	where F: FnOnce(&mut Vec<T>) -> R {
		let slice = self.pointer.as_mut_slice();
		let mut v = unsafe {
			Vec::from_raw_parts(slice.as_mut_ptr(), slice.len(), self.capacity)
		};
		let out = func(&mut v);
		                                                                       
		                                                                  
		                    
		unsafe { self.pointer.set_pointer(v.as_ptr()); }
		                                                                        
		self.capacity = v.capacity();
		mem::forget(v);
		out
	}
}

mod api;
mod iter;
mod ops;
mod traits;

pub use api::*;
pub use iter::*;
