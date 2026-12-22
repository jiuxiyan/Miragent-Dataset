use rancor::Fallible;

use crate::{
    rend::*, traits::CopyOptimization, Archive, Deserialize, Place, Serialize,
};

macro_rules! impl_rend_primitive {
    ($type:ty) => {
        impl Archive for $type {
            const COPY_OPTIMIZATION: CopyOptimization<Self> =
                unsafe { CopyOptimization::enable() };

            type Archived = Self;
            type Resolver = ();

            #[inline]
            fn resolve(&self, _: Self::Resolver, out: Place<Self::Archived>) {
                out.write(*self);
            }
        }

        impl<S: Fallible + ?Sized> Serialize<S> for $type {
            fn serialize(&self, _: &mut S) -> Result<Self::Resolver, S::Error> {
                Ok(())
            }
        }

        impl<D: Fallible + ?Sized> Deserialize<$type, D> for $type {
            fn deserialize(&self, _: &mut D) -> Result<$type, D::Error> {
                Ok(*self)
            }
        }
    };
}

macro_rules! impl_rend_primitives {
    ($($type:ty),* $(,)?) => {
        $(impl_rend_primitive!($type);)*
    };
}

impl_rend_primitives!(
    i16_le,
    i32_le,
    i64_le,
    i128_le,
    u16_le,
    u32_le,
    u64_le,
    u128_le,
    f32_le,
    f64_le,
    char_le,
    NonZeroI16_le,
    NonZeroI32_le,
    NonZeroI64_le,
    NonZeroI128_le,
    NonZeroU16_le,
    NonZeroU32_le,
    NonZeroU64_le,
    NonZeroU128_le,
    i16_be,
    i32_be,
    i64_be,
    i128_be,
    u16_be,
    u32_be,
    u64_be,
    u128_be,
    f32_be,
    f64_be,
    char_be,
    NonZeroI16_be,
    NonZeroI32_be,
    NonZeroI64_be,
    NonZeroI128_be,
    NonZeroU16_be,
    NonZeroU32_be,
    NonZeroU64_be,
    NonZeroU128_be,
);

            
           
                

                                                

           
                             
                                                  
                                                       
                                                                
                                        
                                                        
           
                                                  
                                                       
                                                                 
                                        
                                                        
           

                                                  
                                                       
                                                                
                                        
                                                        
           
                                                  
                                                       
                                                                 
                                        
                                                        
           
     

           
                           
                                                    
                                                           

                                                    
                                                           
     

           
                          
                                              
                                                 

                                              
                                                 
     

           
                            
                                                       
                                                            
                                                                     
                  
                                                                         
                          
          
                                                       
                                                            
                                                                     
                  
                                                                         
                          
          

                                                       
                                                            
                                                                     
                  
                                                                         
                          
          
                                                       
                                                            
                                                                     
                  
                                                                         
                          
          
     

           
                            
                     
                                                    
                                
                                                              
           

                        
                                                       
                                
                                                              
           
     
 
