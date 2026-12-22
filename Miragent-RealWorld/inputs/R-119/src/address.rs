                                                                   
  
                                                                                   
  
                                                                        
                                                                         
                                          
  
                                                      

                                                           
   
                                                                           
                                                                                              
                                                                                                     
                                                                                                  
                                                                     
                                                                                              
                                                           

use std::cmp::{Eq, Ord, PartialEq, PartialOrd};
use std::fmt::Debug;
use std::ops::{Add, BitAnd, BitOr, Not, Sub};

                                                          
pub trait AddressValue {
                                      
    type V: Copy
        + PartialEq
        + Eq
        + PartialOrd
        + Ord
        + Not<Output = Self::V>
        + Add<Output = Self::V>
        + Sub<Output = Self::V>
        + BitAnd<Output = Self::V>
        + BitOr<Output = Self::V>
        + Debug
        + From<u8>;

                                                                    
    fn zero() -> Self::V {
        0u8.into()
    }

                                                                    
    fn one() -> Self::V {
        1u8.into()
    }
}

                                                          
   
                                                                                                
                                                                                                   
                                                                                            
                                        
   
                                                                                                 
                                                                                                 
                      
                                                              
pub trait Address:
    AddressValue
    + Sized
    + Default
    + Copy
    + Eq
    + PartialEq
    + Ord
    + PartialOrd
    + BitAnd<<Self as AddressValue>::V, Output = Self>
    + BitOr<<Self as AddressValue>::V, Output = Self>
{
                                                    
    fn new(addr: Self::V) -> Self;

                                             
    fn raw_value(&self) -> Self::V;

                                                                   
    fn mask(&self, mask: Self::V) -> Self::V {
        self.raw_value() & mask
    }

                                                                        
       
                                             
    fn checked_offset_from(&self, base: Self) -> Option<Self::V>;

                                                                        
       
                                                                                             
                                        
       
                                                                                               
                 
                  
       
           
                                                 
         
                                       
                                       
                                                           
           
    fn unchecked_offset_from(&self, base: Self) -> Self::V {
        self.raw_value() - base.raw_value()
    }

                                                        
    fn checked_align_up(&self, power_of_two: Self::V) -> Option<Self> {
        let mask = power_of_two - Self::one();
        assert_ne!(power_of_two, Self::zero());
        assert_eq!(power_of_two & mask, Self::zero());
        self.checked_add(mask).map(|x| x & !mask)
    }

                                                        
                                                                    
    fn unchecked_align_up(&self, power_of_two: Self::V) -> Self {
        let mask = power_of_two - Self::one();
        self.unchecked_add(mask) & !mask
    }

                                                                       
    fn checked_add(&self, other: Self::V) -> Option<Self>;

                                
       
                                                                                                    
                                                                                         
                    
    fn overflowing_add(&self, other: Self::V) -> (Self, bool);

                                 
       
                                                                                             
                                        
       
                                                                                               
                  
    fn unchecked_add(&self, offset: Self::V) -> Self;

                                                                                                  
    fn checked_sub(&self, other: Self::V) -> Option<Self>;

                                
       
                                                                                            
                                                                                            
                            
    fn overflowing_sub(&self, other: Self::V) -> (Self, bool);

                                
       
                                                                                              
                                        
       
                                                                                               
                 
    fn unchecked_sub(&self, other: Self::V) -> Self;
}

macro_rules! impl_address_ops {
    ($T:ident, $V:ty) => {
        impl AddressValue for $T {
            type V = $V;
        }

        impl Address for $T {
            fn new(value: $V) -> $T {
                $T(value)
            }

            fn raw_value(&self) -> $V {
                self.0
            }

            fn checked_offset_from(&self, base: $T) -> Option<$V> {
                self.0.checked_sub(base.0)
            }

            fn checked_add(&self, other: $V) -> Option<$T> {
                self.0.checked_add(other).map($T)
            }

            fn overflowing_add(&self, other: $V) -> ($T, bool) {
                let (t, ovf) = self.0.overflowing_add(other);
                ($T(t), ovf)
            }

            fn unchecked_add(&self, offset: $V) -> $T {
                $T(self.0 + offset)
            }

            fn checked_sub(&self, other: $V) -> Option<$T> {
                self.0.checked_sub(other).map($T)
            }

            fn overflowing_sub(&self, other: $V) -> ($T, bool) {
                let (t, ovf) = self.0.overflowing_sub(other);
                ($T(t), ovf)
            }

            fn unchecked_sub(&self, other: $V) -> $T {
                $T(self.0 - other)
            }
        }

        impl Default for $T {
            fn default() -> $T {
                Self::new(0 as $V)
            }
        }

        impl BitAnd<$V> for $T {
            type Output = $T;

            fn bitand(self, other: $V) -> $T {
                $T(self.0 & other)
            }
        }

        impl BitOr<$V> for $T {
            type Output = $T;

            fn bitor(self, other: $V) -> $T {
                $T(self.0 | other)
            }
        }
    };
}

            
           
                 

                                                                 
                                
                                        

           
                   
                                                        
                                                                                
     

           
                           
                                      
                                      
                                                              
                                                                  
                                                         
     

           
                      
                                   
                                   
                                   
                                                  
                         
                         
                         
                         
     

           
                   
                                   
                                   
                       
     

           
                                
                   
                                                        
                                    
          
                   
                                                         
                                    
          
                   
                                                                               
                
          
     

           
                   
                                        
                                                             
     

           
                                  
                   
                                                          
                              
          
                   
                                                           
                              
          
     

           
                    
                                    
                                                       
                                              
                                                       
     

                                                                                 
                   
                                                              
                                             
          
                              
                                                             
                                    
                                                                                           
                
                       
                                                   
                                             
              
                       
                                             
                                               
              
         
     

           
                   
                           
                      
                                     
                    
                                                              

                        
                                             
     

                                                                                 
                   
                                                              
                                             
          
                              
                                                             
                                                                                  
                                    
                                                                                           
                
                       
                                                   
                                             
              
                       
                                      
                                                                  
              
                       
                                             
                                               
              
         
     

           
                   
                           
                      
                                     
                    
                                  

                         
                                             
     

           
                       
                                                           
     

           
                       
                                    
                                               
     

           
                      
                                    
                                                    
     
 
