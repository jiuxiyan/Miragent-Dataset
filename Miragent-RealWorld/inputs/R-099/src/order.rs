                

                                                                               
                                                                                  
                                                                             
                                                    

                                                                                 
                                                                              
                                                                             
                                                                      
                           

                                                                             
   

use crate::{
	indices::{
		BitIdx,
		BitMask,
		BitPos,
		Indexable,
	},
	store::BitStore,
};

                                                 
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Msb0;

                                                 
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Lsb0;

                                

       

                                                                                
                                                                            
                              
   
pub trait BitOrder {
	                                                       
	const TYPENAME: &'static str;

	                                                                   
	   
	                
	   
	                                      
	   
	             
	   
	                                                                          
	                                                                  
	                     
	   
	                     
	   
	                                                                    
	                 
	   
	                
	   
	                                                                            
	                                                                          
	                                     
	   
	                                                                          
	                                                                        
	                                              
	   
	                                                                            
	                                                                    
	                                                                            
	                                                                         
	                                                                     
	                                                                    
	                 
	   
	                                                                          
	                                                                         
	                                                                         
	                                                                           
	                                                                   
	                           
	   
	                    
	   
	                                                                      
	                                                                           
	   
	            
	   
	                                                                         
	                                                                   
	                                                             
	fn at<T>(place: BitIdx<T>) -> BitPos<T>
	where T: BitStore;

	                                                               
	   
	                                                                          
	        
	   
	                                                                           
	                                                                         
	                                                                    
	                                                                           
	                                                                       
	   
	                
	   
	                                                          
	   
	             
	   
	                                                                                
	                
	   
	                     
	   
	                                                                           
	                                                                           
	                                                
	   
	                
	   
	                                                                     
	                                                                     
	   
	                                                                       
	                                                            
	   
	            
	   
	                                                                           
	                                                                            
	                                    
	fn mask<T>(place: BitIdx<T>) -> BitMask<T>
	where T: BitStore {
		let place = Self::at::<T>(place);
		debug_assert!(
			*place < T::BITS,
			"Bit position {} must not exceed the type width {}",
			*place,
			T::BITS,
		);
		unsafe { BitMask::new_unchecked(T::from(1) << *place) }
	}
}

impl BitOrder for Msb0 {
	const TYPENAME: &'static str = "Msb0";

	                                                 
	   
	                                                          
	fn at<T>(place: BitIdx<T>) -> BitPos<T>
	where T: BitStore {
		(T::MASK - *place).pos()
	}

	fn mask<T>(place: BitIdx<T>) -> BitMask<T>
	where T: BitStore {
		                                                                     
		                                                                  
		                                                                       
		                              
		unsafe { BitMask::new_unchecked((T::from(1) << T::MASK) >> *place) }
	}
}

impl BitOrder for Lsb0 {
	const TYPENAME: &'static str = "Lsb0";

	                                                 
	   
	                                                          
	fn at<T>(place: BitIdx<T>) -> BitPos<T>
	where T: BitStore {
		(*place).pos()
	}

	fn mask<T>(place: BitIdx<T>) -> BitMask<T>
	where T: BitStore {
		                                    
		unsafe { BitMask::new_unchecked(T::from(1) << *place) }
	}
}

                           

                                                                              
                                                                          
   
#[cfg(target_endian = "big")]
pub type Local = Msb0;

                           

                                                                              
                                                                                
   
#[cfg(target_endian = "little")]
pub type Local = Lsb0;

#[cfg(not(any(target_endian = "big", target_endian = "little")))]
                                                                                                                  

            
                                                                     
           
              

        
                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
  

        
                    
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                    
                                                    
                                                    
                                                    
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
  

        
                    
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
  

                                    
        
                    
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
                                                     
  

        
                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
                                                   
  

        
                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
  

        
                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
  

                                    
        
                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
  
 
