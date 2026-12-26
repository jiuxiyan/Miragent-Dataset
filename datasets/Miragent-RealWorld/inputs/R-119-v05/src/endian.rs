                                                               
                                                                         
                                          
  
                                                      

                                                                                 
   
                                                                                            
                                
   
              
   
       
                                  
     
                                
                                
   
                                 
                                 
                    
                    
   
                                                         
                                                         
   
                                    
                           
                                 
                           
   
                                 
       

use std::mem::{align_of, size_of};

use crate::bytes::ByteValued;

macro_rules! const_assert {
    ($condition:expr) => {
        let _ = [(); 0 - !$condition as usize];
    };
}

macro_rules! endian_type {
    ($old_type:ident, $new_type:ident, $to_new:ident, $from_new:ident) => {
                                                                    
           
                                                        
        #[derive(Copy, Clone, Eq, PartialEq, Debug, Default)]
        pub struct $new_type($old_type);

        impl $new_type {
            fn _assert() {
                const_assert!(align_of::<$new_type>() == align_of::<$old_type>());
                const_assert!(size_of::<$new_type>() == size_of::<$old_type>());
            }

                                                         
            pub fn to_native(self) -> $old_type {
                $old_type::$from_new(self.0)
            }
        }

                                                                                              
                         
        unsafe impl ByteValued for $new_type {}

        impl PartialEq<$old_type> for $new_type {
            fn eq(&self, other: &$old_type) -> bool {
                self.0 == $old_type::$to_new(*other)
            }
        }

        impl PartialEq<$new_type> for $old_type {
            fn eq(&self, other: &$new_type) -> bool {
                $old_type::$to_new(other.0) == *self
            }
        }

        impl From<$new_type> for $old_type {
            fn from(v: $new_type) -> $old_type {
                v.to_native()
            }
        }

        impl From<$old_type> for $new_type {
            fn from(v: $old_type) -> $new_type {
                $new_type($old_type::$to_new(v))
            }
        }
    };
}

endian_type!(u16, Le16, to_le, from_le);
endian_type!(u32, Le32, to_le, from_le);
endian_type!(u64, Le64, to_le, from_le);
endian_type!(usize, LeSize, to_le, from_le);
endian_type!(u16, Be16, to_be, from_be);
endian_type!(u32, Be32, to_be, from_be);
endian_type!(u64, Be64, to_be, from_be);
endian_type!(usize, BeSize, to_be, from_be);

            
           
                                                 
                 

                           
                            

                                    
                                     
                                 
                                      
                                            

                              
                                                                         
                            
                             

                                              
                       
                                       
                                           

                                                               
                                                            
                                                                 
                                                                                     

                                
                                                               
                            
                                                                            
                     

                                               
                                                        

                                           
                                           
                 
             
          
     

                                                      
                                                      
                                                      
                                                             
                                                   
                                                   
                                                   
                                                          
 
