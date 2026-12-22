                              

                                                                           
                                                                             
                                                                             
     
   

use crate::{
	domain::*,
	indices::{
		BitIdx,
		Indexable,
	},
	order::BitOrder,
	slice::BitSlice,
	store::BitStore,
};

use core::{
	fmt::{
		self,
		Debug,
		Formatter,
	},
	marker::PhantomData,
	mem::size_of,
	ptr::NonNull,
	slice,
};

                                    
                            

                                                     
const PTR_BITS: usize = size_of::<*const u8>() * 8;

                                                                            
                                       

        

                                                                    
                                                                        
                                

                 

                              
   
#[derive(Clone, Copy)]
              
pub(crate) union Pointer<T>
where T: BitStore {
	                                                       
	a: *const <T as BitStore>::Access,
	                                
	r: *const T,
	                                 
	w: *mut T,
	                                          
	u: usize,
}

impl<T> Pointer<T>
where T: BitStore {
	                                                     
	   
	                
	   
	             
	   
	             
	   
	                                                                           
	             
	#[inline]
	pub(crate) fn a(self) -> *const <T as BitStore>::Access {
		unsafe { self.a }
	}

	                                           
	   
	                
	   
	             
	   
	             
	   
	                                          
	#[inline]
	pub(crate) fn r(self) -> *const T {
		unsafe { self.r }
	}

	                                            
	   
	                
	   
	             
	   
	             
	   
	                                           
	#[inline]
	pub(crate) fn w(self) -> *mut T {
		unsafe { self.w }
	}

	                                                  
	   
	                
	   
	             
	   
	             
	   
	                                          
	#[inline]
	pub(crate) fn u(self) -> usize {
		unsafe { self.u }
	}
}

impl<T> From<&T> for Pointer<T>
where T: BitStore {
	fn from(r: &T) -> Self {
		Self { r }
	}
}

impl<T> From<*const T> for Pointer<T>
where T: BitStore {
	fn from(r: *const T) -> Self {
		Self { r }
	}
}

impl<T> From<&mut T> for Pointer<T>
where T: BitStore {
	fn from(w: &mut T) -> Self {
		Self { w }
	}
}

impl<T> From<*mut T> for Pointer<T>
where T: BitStore {
	fn from(w: *mut T) -> Self {
		Self { w }
	}
}

impl<T> From<usize> for Pointer<T>
where T: BitStore {
	fn from(u: usize) -> Self {
		Self { u }
	}
}

                                                    

        

                                                                             
                                                                                
                                                                           
                                                                 

      
                     
               
                                                
                                         
                                                

                      
                                           
  
   

                                                                               
                                                                            
                                                                               
                         

        

                                                                           
       

               

                                                                            
                                                                               
                                                 
                                              

              

                                                                            
                                                                           
                                         

                 

                                                                               
                                                       

                                           
                                           
                                           
                                           
                                           
                                           

                                                                               
                                                                             
              

                                                                               
                                                           

            

                                                                     

             

                                                                              
                                         

              

                                                                             
                                                                               
                                                                              
                                                                             
                                          

                    

                                                                    
                                                                             
                                                                               
                                                                      

                 

                                                                   

        

                                                                       
                                                                               
                      

                    

                                                                         
                                                                                
                                                                             
       
   
#[repr(C)]
#[derive(Clone, Copy, Eq, Hash, PartialEq, PartialOrd, Ord)]
pub struct BitPtr<T = u8>
where T: BitStore {
	_ty: PhantomData<T>,
	                                                                         
	   
	                                                                          
	                                                                           
	                                                                            
	                                                                        
	                                                               
	                 
	   
	                                                                        
	                                                                           
	                                               
	   
	                                              
	ptr: NonNull<u8>,
	                                                                    
	                
	   
	                                                                           
	                                               
	   
	                                     
	len: usize,
}

impl<T> BitPtr<T>
where T: BitStore {
	                                                             
	pub const PTR_DATA_MASK: usize = !Self::PTR_HEAD_MASK;

	                                                                           
	                    
	pub const PTR_HEAD_BITS: usize = T::INDX as usize - Self::LEN_HEAD_BITS;

	                                                             
	pub const PTR_HEAD_MASK: usize = T::MASK as usize >> Self::LEN_HEAD_BITS;

	                                                                          
	                    
	   
	                                                                            
	                        
	pub const LEN_HEAD_BITS: usize = 3;

	                                                             
	pub const LEN_HEAD_MASK: usize = 0b0111;

	                                                                    
	                    
	pub const MAX_ELTS: usize = (Self::MAX_BITS >> 3) + 1;

	                                    
	pub const MAX_BITS: usize = !0 >> Self::LEN_HEAD_BITS;

	                                           
	   
	                                                                        
	                                                                     
	                           
	   
	             
	   
	                                               
	   
	            
	   
	                                                                      
	pub fn empty() -> Self {
		Self {
			_ty: PhantomData,
			ptr: NonNull::dangling(),
			len: 0,
		}
	}

	                                                      
	   
	                
	   
	                                         
	   
	             
	   
	                                                                       
	                                                                  
	   
	            
	   
	                                                                        
	         
	   
	            
	   
	                                                                        
	                                       
	#[cfg(feature = "alloc")]
	pub(crate) fn uninhabited(ptr: impl Into<Pointer<T>>) -> Self {
		let ptr = ptr.into();
		                                                                    
		                                          
		assert!(
			(ptr.u()).trailing_zeros() as usize >= Self::PTR_HEAD_BITS,
			"Pointer {:p} does not satisfy minimum alignment requirements {}",
			ptr.r(),
			Self::PTR_HEAD_BITS,
		);
		Self {
			_ty: PhantomData,
			ptr: NonNull::new(ptr.w() as *mut u8)
				.unwrap_or_else(NonNull::dangling),
			len: 0,
		}
	}

	                                               
	   
	                
	   
	                                                          
	                                                                      
	              
	                                                                            
	                
	   
	             
	   
	                                                                            
	                                                                 
	                                                                       
	                                                       
	   
	            
	   
	                                                 
	   
	                                                         
	                                             
	                                                                          
	                          
	   
	            
	   
	                                                                       
	                                                                            
	                                                                          
	                                                                      
	                                         
	pub(crate) fn new(
		data: impl Into<Pointer<T>>,
		head: BitIdx<T>,
		bits: usize,
	) -> Self {
		let data = data.into();

		                                         
		if data.r().is_null() {
			return Self::empty();
		}

		assert!(
			data.u().trailing_zeros() as usize >= Self::PTR_HEAD_BITS,
			"BitPtr domain pointer ({:p}) to {} must be aligned to at least {}",
			data.r(),
			T::TYPENAME,
			Self::PTR_HEAD_BITS,
		);

		assert!(
			bits <= Self::MAX_BITS,
			"BitPtr cannot address {} bits; the maximum is {}",
			bits,
			Self::MAX_BITS,
		);

		let elts = head.span(bits).0;
		let tail = data.r().wrapping_add(elts);
		assert!(
			tail >= data.r(),
			"BitPtr region cannot wrap the address space: {:p} + {:02X} = {:p}",
			data.r(),
			elts,
			tail,
		);

		unsafe { Self::new_unchecked(data, head, bits) }
	}

	                                                                       
	           
	   
	            
	   
	                                                                            
	                                                                           
	                                                                       
	                                                                      
	                                                        
	   
	                
	   
	                  
	   
	             
	   
	                  
	   
	                          
	pub(crate) unsafe fn new_unchecked(
		data: impl Into<Pointer<T>>,
		head: BitIdx<T>,
		bits: usize,
	) -> Self {
		let (data, head) = (data.into(), *head as usize);

		let ptr_data = data.u() & Self::PTR_DATA_MASK;
		let ptr_head = head >> Self::LEN_HEAD_BITS;

		let len_head = head & Self::LEN_HEAD_MASK;
		let len_bits = bits << Self::LEN_HEAD_BITS;

		let ptr: Pointer<u8> = (ptr_data | ptr_head).into();

		Self {
			_ty: PhantomData,
			ptr: NonNull::new_unchecked(ptr.w()),
			len: len_bits | len_head,
		}
	}

	                                                      
	   
	                
	   
	             
	   
	             
	   
	                                                                            
	                                                               
	   
	            
	   
	                                                                          
	                                                     
	#[inline]
	pub(crate) fn pointer(&self) -> Pointer<T> {
		(self.ptr.as_ptr() as usize & Self::PTR_DATA_MASK).into()
	}

	                                                                        
	                                             
	   
	                
	   
	                 
	                                                                          
	             
	   
	            
	   
	                                                                  
	#[inline]
	#[cfg(feature = "alloc")]
	pub(crate) unsafe fn set_pointer(&mut self, ptr: impl Into<Pointer<T>>) {
		let mut data = ptr.into();
		if data.r().is_null() {
			*self = Self::empty();
			return;
		}
		data.u &= Self::PTR_DATA_MASK;
		data.u |= self.ptr.as_ptr() as usize & Self::PTR_HEAD_MASK;
		self.ptr = NonNull::new_unchecked(data.w() as *mut u8);
	}

	                                                
	   
	                
	   
	             
	   
	             
	   
	                                                                            
	                                              
	#[inline]
	pub fn head(&self) -> BitIdx<T> {
		let ptr = self.ptr.as_ptr() as usize;
		let ptr_head = (ptr & Self::PTR_HEAD_MASK) << Self::LEN_HEAD_BITS;
		let len_head = self.len & Self::LEN_HEAD_MASK;
		((ptr_head | len_head) as u8).idx()
	}

	#[cfg(feature = "alloc")]
	pub unsafe fn set_head(&mut self, head: BitIdx<T>) {
		let head = *head as usize;
		let mut ptr = self.ptr.as_ptr() as usize;

		                                                
		ptr &= !Self::PTR_HEAD_MASK;
		                                                                      
		ptr |= head >> Self::LEN_HEAD_BITS;
		self.ptr = NonNull::new_unchecked(ptr as *mut u8);

		                                               
		self.len &= !Self::LEN_HEAD_MASK;
		                                                                     
		self.len |= head & Self::LEN_HEAD_MASK;
	}

	                                                               
	   
	                
	   
	             
	   
	             
	   
	                                          
	#[inline]
	pub fn len(&self) -> usize {
		self.len >> Self::LEN_HEAD_BITS
	}

	                                                                          
	                  
	   
	                
	   
	                 
	                                                                    
	   
	            
	   
	                                                                           
	#[inline]
	pub unsafe fn set_len(&mut self, len: usize) {
		let n = (len << Self::LEN_HEAD_BITS) | (self.len & Self::LEN_HEAD_MASK);
		self.len = n;
	}

	                                                         
	   
	                
	   
	             
	   
	             
	   
	                                                                       
	             
	                                                                      
	                                                             
	#[inline]
	pub(crate) fn raw_parts(&self) -> (Pointer<T>, BitIdx<T>, usize) {
		(self.pointer(), self.head(), self.len())
	}

	                                                           
	   
	                
	   
	             
	   
	             
	   
	                                                   
	   
	            
	   
	                                                                       
	           
	pub fn elements(&self) -> usize {
		self.head().span(self.len()).0
	}

	                                                                           
	   
	                
	   
	             
	   
	             
	   
	                                                                           
	                                                                     
	                    
	                                    
          
                                          
                                              

                             
                     
   

                                                                    
                                     
                                                              
                                                                    
                                                                     
                                                                       
                      
                                                        
  

	                                                                  
	   
	                
	   
	             
	   
	             
	   
	                                                                      
	   
	               
	   
	                                                                   
	#[inline]
	pub fn as_slice<'a>(&self) -> &'a [T] {
		unsafe { slice::from_raw_parts(self.pointer().r, self.elements()) }
	}

	                                                                          
	   
	                
	   
	             
	   
	             
	   
	                                                                      
	   
	               
	   
	                                                                   
	#[inline]
	pub fn as_mut_slice<'a>(&self) -> &'a mut [T] {
		unsafe { slice::from_raw_parts_mut(self.pointer().w, self.elements()) }
	}

	                                                                            
	   
	                
	   
	             
	   
	             
	   
	                                                                      
	   
	               
	   
	                                                                   
	#[inline]
	pub fn as_access_slice<'a>(&self) -> &'a [T::Access] {
		unsafe { slice::from_raw_parts(self.pointer().a, self.elements()) }
	}

	                                                         
	   
	                
	   
	            
	   
	             
	   
	                                                                       
	           
	#[inline]
	pub(crate) fn domain<'a>(self) -> BitDomain<'a, T> {
		self.into()
	}

	                                                                  
	   
	                
	   
	                                                
	   
	             
	   
	                                                   
	pub(crate) fn from_bitslice<O>(bs: &BitSlice<O, T>) -> Self
	where O: BitOrder {
		let src = unsafe { &*(bs as *const BitSlice<O, T> as *const [()]) };
		let ptr = Pointer::from(src.as_ptr() as *const u8);
		let (ptr, len) = match (ptr.w(), src.len()) {
			(_, 0) => (NonNull::dangling(), 0),
			(p, _) if p.is_null() => unreachable!("Rust forbids null refs"),
			(p, l) => (unsafe { NonNull::new_unchecked(p) }, l),
		};
		Self { ptr, len, _ty: PhantomData }
	}

	                                                                      
	   
	                
	   
	            
	   
	             
	   
	                                                           
	pub(crate) fn into_bitslice<'a, O>(self) -> &'a BitSlice<O, T>
	where O: BitOrder {
		unsafe {
			&*(slice::from_raw_parts(
				Pointer::from(self.ptr.as_ptr()).r() as *const (),
				self.len,
			) as *const [()] as *const BitSlice<O, T>)
		}
	}

	                                                                   
	   
	                
	   
	            
	   
	             
	   
	                                                           
	pub(crate) fn into_bitslice_mut<'a, O>(self) -> &'a mut BitSlice<O, T>
	where O: BitOrder {
		unsafe {
			&mut *(slice::from_raw_parts_mut(
				Pointer::from(self.ptr.as_ptr()).w() as *mut (),
				self.len,
			) as *mut [()] as *mut BitSlice<O, T>)
		}
	}

	                                                                
	#[cfg(feature = "alloc")]
	pub(crate) fn as_mut_ptr<O>(self) -> *mut BitSlice<O, T>
	where O: BitOrder {
		self.into_bitslice_mut() as *mut BitSlice<O, T>
	}

	                                                                            
	#[cfg(feature = "alloc")]
	pub(crate) fn from_mut_ptr<O>(ptr: *mut BitSlice<O, T>) -> Self
	where O: BitOrder {
		unsafe { &*ptr }.bitptr()
	}
}

                                                                              
                               

        

                                                                        
                                                                               
                                 
   
impl<T> AsMut<[T]> for BitPtr<T>
where T: BitStore {
	fn as_mut(&mut self) -> &mut [T] {
		self.as_mut_slice()
	}
}

                                                                             
                                   
impl<T> AsRef<[T]> for BitPtr<T>
where T: BitStore {
	fn as_ref(&self) -> &[T] {
		self.as_slice()
	}
}

impl<'a, O, T> From<&'a BitSlice<O, T>> for BitPtr<T>
where O: BitOrder, T: 'a + BitStore {
	fn from(src: &'a BitSlice<O, T>) -> Self {
		Self::from_bitslice(src)
	}
}

impl<'a, O, T> From<&'a mut BitSlice<O, T>> for BitPtr<T>
where O: BitOrder, T: 'a + BitStore {
	fn from(src: &'a mut BitSlice<O, T>) -> Self {
		Self::from_bitslice(src)
	}
}

                                            
impl<T> Default for BitPtr<T>
where T: BitStore {
	                                           
	   
	                                                                            
	                                                                            
	              
	fn default() -> Self {
		Self::empty()
	}
}

                                                     
impl<T> Debug for BitPtr<T>
where T: BitStore {
	fn fmt(&self, f: &mut Formatter) -> fmt::Result {
		struct HexPtr<T: BitStore>(*const T);
		impl<T: BitStore> Debug for HexPtr<T> {
			fn fmt(&self, f: &mut Formatter) -> fmt::Result {
				write!(f, "0x{:0>1$X}", self.0 as usize, PTR_BITS >> 2)
			}
		}

		struct BinAddr<T: BitStore>(BitIdx<T>);
		impl<T: BitStore> Debug for BinAddr<T> {
			fn fmt(&self, f: &mut Formatter) -> fmt::Result {
				write!(f, "0b{:0>1$b}", *self.0, T::INDX as usize)
			}
		}

		write!(f, "BitPtr<{}>", T::TYPENAME)?;
		f.debug_struct("")
			.field("data", &HexPtr::<T>(self.pointer().r()))
			.field("head", &BinAddr::<T>(self.head()))
			.field("bits", &self.len())
			.finish()
	}
}

            
           
              

        
                            
                                             

                                              
                                             
  

        
                             
                                              

                                                    
                                              
  

        
                             
                                              

                                                    
                                              
  

                                    
        
                             
                                              

                                                    
                                              
  

        
             
                              
                                                                      
                                                    
                               
                            
                             
  

        
             
                      
                                                   
                                                               

                          
                            
                            
  

                  
        
                
                
                                                                              
  
 
