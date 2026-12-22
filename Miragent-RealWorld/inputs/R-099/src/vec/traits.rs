                                               

                                                    
   

use super::*;

use crate::{
	order::BitOrder,
	store::BitStore,
};

use alloc::{
	borrow::{
		Borrow,
		BorrowMut,
		ToOwned,
	},
	boxed::Box,
	vec::Vec,
};

use core::{
	cmp::Ordering,
	fmt::{
		self,
		Binary,
		Debug,
		Display,
		Formatter,
		LowerHex,
		Octal,
		UpperHex,
	},
	hash::{
		Hash,
		Hasher,
	},
	marker::PhantomData,
	mem,
};

                                                               
impl<O, T> Borrow<BitSlice<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                         
	   
	                
	   
	             
	   
	             
	   
	                                        
	   
	              
	   
	           
	                           
	                            
	   
	                            
	                                    
	                     
	       
	fn borrow(&self) -> &BitSlice<O, T> {
		self.as_bitslice()
	}
}

                                                               
impl<O, T> BorrowMut<BitSlice<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                                 
	   
	                
	   
	                 
	   
	             
	   
	                                                
	   
	              
	   
	           
	                           
	                               
	   
	                                
	                                            
	                     
	                     
	                    
	       
	fn borrow_mut(&mut self) -> &mut BitSlice<O, T> {
		self.as_mut_bitslice()
	}
}

impl<O, T> Clone for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn clone(&self) -> Self {
		let new_vec = self.as_slice().to_owned();
		let capacity = new_vec.capacity();
		let mut pointer = self.pointer;
		unsafe { pointer.set_pointer(new_vec.as_ptr()); }
		mem::forget(new_vec);
		Self {
			_order: PhantomData,
			pointer,                                                   
			capacity,
		}
	}

	fn clone_from(&mut self, other: &Self) {
		let slice = other.pointer.as_slice();
		self.clear();
		                                                                        
		                                
		let (ptr, capacity) = self.with_vec(|v| {
			v.copy_from_slice(slice);
			(v.as_ptr(), v.capacity())
		});
		                               
		let mut pointer = other.pointer;
		                                             
		unsafe { pointer.set_pointer(ptr); }
		                                     
		self.pointer = pointer;
		self.capacity = capacity;
	}
}

impl<O, T> Eq for BitVec<O, T>
where O: BitOrder, T: BitStore {}

impl<O, T> Ord for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn cmp(&self, rhs: &Self) -> Ordering {
		self.as_bitslice().cmp(rhs.as_bitslice())
	}
}

                                                                      

                                                                       

                                                                             
                                                           
   
impl<A, B, C, D> PartialEq<BitVec<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	                                  
	   
	                
	   
	             
	                                         
	   
	             
	   
	                                      
	   
	              
	   
	           
	                           
	   
	                                                              
	                                                              
	                    
	       
	   
	                                                                           
	                                     
	   
	           
	                           
	   
	                                                            
	                                                            
	   
	                     
	                                           
	       
	fn eq(&self, rhs: &BitVec<C, D>) -> bool {
		self.as_bitslice().eq(rhs.as_bitslice())
	}
}

impl<A, B, C, D> PartialEq<BitSlice<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn eq(&self, rhs: &BitSlice<C, D>) -> bool {
		self.as_bitslice().eq(rhs)
	}
}

impl<A, B, C, D> PartialEq<BitVec<C, D>> for BitSlice<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn eq(&self, rhs: &BitVec<C, D>) -> bool {
		self.eq(rhs.as_bitslice())
	}
}

impl<A, B, C, D> PartialEq<&BitSlice<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn eq(&self, rhs: &&BitSlice<C, D>) -> bool {
		self.as_bitslice().eq(*rhs)
	}
}

                                                                   
                                                             
                                                     
                                
     
    

impl<A, B, C, D> PartialEq<BitVec<C, D>> for &BitSlice<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn eq(&self, rhs: &BitVec<C, D>) -> bool {
		self.eq(rhs.as_bitslice())
	}
}

                                                                   
                                                             
                                              
                                   
     
    

                                                                    

                                                                           
                                                                          
                                                                         

                                                                           
        
   
impl<A, B, C, D> PartialOrd<BitVec<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	                                        
	   
	                
	   
	             
	                                         
	   
	             
	   
	                                             
	   
	              
	   
	           
	                           
	   
	                                
	                                
	                                   
	                   
	                   
	       
	fn partial_cmp(&self, rhs: &BitVec<C, D>) -> Option<Ordering> {
		self.as_bitslice().partial_cmp(rhs.as_bitslice())
	}
}

impl<A, B, C, D> PartialOrd<BitSlice<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn partial_cmp(&self, rhs: &BitSlice<C, D>) -> Option<Ordering> {
		self.as_bitslice().partial_cmp(rhs)
	}
}

impl<A, B, C, D> PartialOrd<BitVec<C, D>> for BitSlice<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn partial_cmp(&self, rhs: &BitVec<C, D>) -> Option<Ordering> {
		self.partial_cmp(rhs.as_bitslice())
	}
}

impl<A, B, C, D> PartialOrd<&BitSlice<C, D>> for BitVec<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn partial_cmp(&self, rhs: &&BitSlice<C, D>) -> Option<Ordering> {
		self.as_bitslice().partial_cmp(*rhs)
	}
}

impl<A, B, C, D> PartialOrd<BitVec<C, D>> for &BitSlice<A, B>
where A: BitOrder, B: BitStore, C: BitOrder, D: BitStore {
	fn partial_cmp(&self, rhs: &BitVec<C, D>) -> Option<Ordering> {
		self.partial_cmp(rhs.as_bitslice())
	}
}

                                                                    
                                                             
                                                                          
                                         
     
    

                                                                    
                                                             
                                                                   
                                            
     
    

impl<O, T> AsMut<BitSlice<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn as_mut(&mut self) -> &mut BitSlice<O, T> {
		self.as_mut_bitslice()
	}
}

                                                                                
                              
impl<O, T> AsMut<[T]> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn as_mut(&mut self) -> &mut [T] {
		self.as_mut_slice()
	}
}

impl<O, T> AsRef<BitSlice<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn as_ref(&self) -> &BitSlice<O, T> {
		self.as_bitslice()
	}
}

                                                                               
                              
impl<O, T> AsRef<[T]> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                  
	   
	              
	   
	           
	                           
	   
	                                                          
	                                                 
	       
	fn as_ref(&self) -> &[T] {
		self.as_slice()
	}
}

impl<O, T> From<&BitSlice<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: &BitSlice<O, T>) -> Self {
		Self::from_bitslice(src)
	}
}

                                               

                                                                            
    
   
impl<O, T> From<&[bool]> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: &[bool]) -> Self {
		src.iter().cloned().collect()
	}
}

impl<O, T> From<BitBox<O, T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: BitBox<O, T>) -> Self {
		Self::from_boxed_bitslice(src)
	}
}

impl<O, T> From<&[T]> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: &[T]) -> Self {
		Self::from_slice(src)
	}
}

impl<O, T> From<Box<[T]>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: Box<[T]>) -> Self {
		Self::from_boxed_bitslice(BitBox::from_boxed_slice(src))
	}
}

impl<O, T> Into<Box<[T]>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn into(self) -> Box<[T]> {
		self.into_boxed_slice()
	}
}

                                                 

                                                                             
                                                                             
                                   
   
impl<O, T> From<Vec<T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn from(src: Vec<T>) -> Self {
		Self::from_vec(src)
	}
}

impl<O, T> Into<Vec<T>> for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn into(self) -> Vec<T> {
		self.into_vec()
	}
}

impl<O, T> Default for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn default() -> Self {
		Self::new()
	}
}

impl<O, T> Binary for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn fmt(&self, fmt: &mut Formatter) -> fmt::Result {
		Binary::fmt(self.as_bitslice(), fmt)
	}
}

                                      

                                                                              
                                                                               
                                                                            
                                                                             
                                                

                                                                                
                     
   
impl<O, T> Debug for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                                            
	   
	              
	   
	           
	                           
	   
	                               
	                                                    
	      
	               
	                                             
	                          
	      
	       
	fn fmt(&self, f: &mut Formatter) -> fmt::Result {
		f.write_str("BitVec<")?;
		f.write_str(O::TYPENAME)?;
		f.write_str(", ")?;
		f.write_str(T::TYPENAME)?;
		f.write_str("> ")?;
		Display::fmt(&**self, f)
	}
}

                                       

                                                                               
                                                                         
                                                               

                                                                   

                                                                         
                                      
   
impl<O, T> Display for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                              
	   
	              
	   
	           
	                           
	   
	                                                             
	                                                     
	       
	fn fmt(&self, f: &mut Formatter) -> fmt::Result {
		Display::fmt(&**self, f)
	}
}

impl<O, T> LowerHex for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn fmt(&self, fmt: &mut Formatter) -> fmt::Result {
		LowerHex::fmt(self.as_bitslice(), fmt)
	}
}

impl<O, T> Octal for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn fmt(&self, fmt: &mut Formatter) -> fmt::Result {
		Octal::fmt(self.as_bitslice(), fmt)
	}
}

impl<O, T> UpperHex for BitVec<O, T>
where O: BitOrder, T: BitStore {
	fn fmt(&self, fmt: &mut Formatter) -> fmt::Result {
		UpperHex::fmt(self.as_bitslice(), fmt)
	}
}

                                                                              
impl<O, T> Hash for BitVec<O, T>
where O: BitOrder, T: BitStore {
	                                                                       
	   
	                
	   
	             
	                                                                  
	fn hash<H: Hasher>(&self, hasher: &mut H) {
		<BitSlice<O, T> as Hash>::hash(self, hasher)
	}
}

                                                                           
unsafe impl<O, T> Send for BitVec<O, T>
where O: BitOrder, T: BitStore {}

                                                       
unsafe impl<O, T> Sync for BitVec<O, T>
where O: BitOrder, T: BitStore {}
