                        

                                                                             
                                                                           
                                                                              
                                                                                
                                                                              
                                                                            
                       

                                                                                
                                                                          
                                                                               
                                                                              
                                                                       
   

use crate::{
	access::BitAccess,
	indices::BitIdx,
	order::BitOrder,
	slice::BitSlice,
	store::BitStore,
};

use core::{
	marker::PhantomData,
	ops::{
		Deref,
		DerefMut,
	},
	ptr::NonNull,
};

                                                      

                                                                              
                                                                             
                                                                              
                                                                            
               

                                                                               
                                                                           
                                                                              
                                                   
   
pub struct BitMut<'a, O, T>
where O: BitOrder, T: 'a + BitStore {
	                                                                         
	pub(super) _parent: PhantomData<&'a mut BitSlice<O, T>>,
	                                                                   
	pub(super) data: NonNull<T::Access>,
	                                                                
	pub(super) head: BitIdx<T>,
	                                    
	pub(super) bit: bool,
}

impl<O, T> Deref for BitMut<'_, O, T>
where O: BitOrder, T: BitStore {
	type Target = bool;

	fn deref(&self) -> &Self::Target {
		&self.bit
	}
}

impl<O, T> DerefMut for BitMut<'_, O, T>
where O: BitOrder, T: BitStore {
	fn deref_mut(&mut self) -> &mut Self::Target {
		&mut self.bit
	}
}

impl<O, T> Drop for BitMut<'_, O, T>
where O: BitOrder, T: BitStore {
	fn drop(&mut self) {
		unsafe { (*self.data.as_ptr()).set::<O>(self.head, self.bit) }
	}
}
