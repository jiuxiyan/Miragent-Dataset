use core::num::{NonZeroI8, NonZeroU8};

use crate::{
    boxed::ArchivedBox,
    niche::{
        niched_option::NichedOption,
        niching::{
            Bool, DefaultNiche, NaN, Niching, Null, SharedNiching, Zero,
        },
    },
    primitive::{
        ArchivedF32, ArchivedF64, ArchivedI128, ArchivedI16, ArchivedI32,
        ArchivedI64, ArchivedNonZeroI128, ArchivedNonZeroI16,
        ArchivedNonZeroI32, ArchivedNonZeroI64, ArchivedNonZeroU128,
        ArchivedNonZeroU16, ArchivedNonZeroU32, ArchivedNonZeroU64,
        ArchivedU128, ArchivedU16, ArchivedU32, ArchivedU64,
    },
    traits::ArchivePointee,
    Place, Portable, RelPtr,
};

macro_rules! impl_default_niche {
    ($ty:ty, $niche:ty) => {
        impl Niching<$ty> for DefaultNiche {
            unsafe fn is_niched(niched: *const $ty) -> bool {
                unsafe { <$niche as Niching<$ty>>::is_niched(niched) }
            }

            fn resolve_niched(out: Place<$ty>) {
                <$niche as Niching<$ty>>::resolve_niched(out)
            }
        }
    };
}

// Zero

macro_rules! impl_nonzero_zero_niching {
    ($nz:ty, $int:ty) => {
        impl Niching<$nz> for Zero {
            unsafe fn is_niched(niched: *const $nz) -> bool {
                let value = unsafe { &*niched.cast::<$int>() };
                *value == 0
            }

            fn resolve_niched(out: Place<$nz>) {
                let out = unsafe { out.cast_unchecked::<$int>() };
                out.write(0.into());
            }
        }

        impl_default_niche!($nz, Zero);
    };
}

impl_nonzero_zero_niching!(NonZeroU8, u8);
impl_nonzero_zero_niching!(ArchivedNonZeroU16, ArchivedU16);
impl_nonzero_zero_niching!(ArchivedNonZeroU32, ArchivedU32);
impl_nonzero_zero_niching!(ArchivedNonZeroU64, ArchivedU64);
impl_nonzero_zero_niching!(ArchivedNonZeroU128, ArchivedU128);

impl_nonzero_zero_niching!(NonZeroI8, i8);
impl_nonzero_zero_niching!(ArchivedNonZeroI16, ArchivedI16);
impl_nonzero_zero_niching!(ArchivedNonZeroI32, ArchivedI32);
impl_nonzero_zero_niching!(ArchivedNonZeroI64, ArchivedI64);
impl_nonzero_zero_niching!(ArchivedNonZeroI128, ArchivedI128);

// NaN

macro_rules! impl_float_nan_niching {
    ($fl:ty, $ar:ty) => {
        impl Niching<$ar> for NaN {
            unsafe fn is_niched(niched: *const $ar) -> bool {
                unsafe { (*niched).to_native().is_nan() }
            }

            fn resolve_niched(out: Place<$ar>) {
                out.write(<$fl>::NAN.into());
            }
        }
    };
}

impl_float_nan_niching!(f32, ArchivedF32);
impl_float_nan_niching!(f64, ArchivedF64);

// Bool

impl Niching<bool> for Bool {
    unsafe fn is_niched(niched: *const bool) -> bool {
        unsafe { (*niched.cast::<u8>()) > 1 }
    }

    fn resolve_niched(out: Place<bool>) {
        unsafe { out.cast_unchecked::<u8>().write(2) };
    }
}

impl_default_niche!(bool, Bool);

// Null

impl<T> Niching<ArchivedBox<T>> for Null
where
    T: ArchivePointee + Portable + ?Sized,
{
    unsafe fn is_niched(niched: *const ArchivedBox<T>) -> bool {
        unsafe { (*niched.cast::<RelPtr<T>>()).is_invalid() }
    }

    fn resolve_niched(out: Place<ArchivedBox<T>>) {
        let out = unsafe { out.cast_unchecked::<RelPtr<T>>() };
        RelPtr::emplace_invalid(out);
    }
}

impl<T> Niching<ArchivedBox<T>> for DefaultNiche
where
    T: ArchivePointee + Portable + ?Sized,
{
    unsafe fn is_niched(niched: *const ArchivedBox<T>) -> bool {
        unsafe { <Null as Niching<ArchivedBox<T>>>::is_niched(niched) }
    }

    fn resolve_niched(out: Place<ArchivedBox<T>>) {
        <Null as Niching<ArchivedBox<T>>>::resolve_niched(out);
    }
}

// SharedNiching

impl<T, N1, N2> Niching<NichedOption<T, N1>> for N2
where
    T: SharedNiching<N1, N2>,
    N1: Niching<T>,
    N2: Niching<T>,
{
    unsafe fn is_niched(niched: *const NichedOption<T, N1>) -> bool {
        unsafe { <Self as Niching<T>>::is_niched(niched.cast()) }
    }

    fn resolve_niched(out: Place<NichedOption<T, N1>>) {
        <Self as Niching<T>>::resolve_niched(unsafe { out.cast_unchecked() })
    }
}

            
           
                              

                
                    
                                                                             
                     
          
                           
                                                  
                                           
                                        
      

           
                      
                                                                    
                                     
                         
                                
                         
                                 
                            
                                            
                          
         

                       
                                 
                          
                                     
                                                                   
                                  
                 
             
         

                                                                    
                                     
                       
                                                               
                             
                                
                                                        
                                
         

                                                                    
                                     
                      
                                        
                                  
         

                   
                                        
                                             
          
                                                                            

                      
                                  
                   
                                                         
              
                   
                                    
                            
                                                
                   
              
          

                                                  
                                              
           
                                                  
                                                          
                                        
                                        
           
                                                  
                                                          
                                        
                                               
                                           
                                         
                                        
           
     

           
                    
                                                                    
                                     
                       
                                   
               
                                    
                           
              
              
         

                                                                    
                                     
                       
                                                     
                                       
         

                                                                    
                                     
                      
                                          
                                  
         

                                                                               
                                                                            

                      
                                  
                   
                                                       
              
                   
                                    
                                                      
                   
              
                   
                                    
                                                                    
                   
              
                   
                                    
                                                                  
                   
              
                   
                                    
                                                
                   
              
          

                                                  
                                              
           
                                                  
                                                          
                                               
           
                                                  
                                                          
                                                             
                            
                                                      
                                                              
             
           
                                            
                                                                    
                                              
           
                                                  
                                                          
                                                             
                            
                                                  
                                                         
                 
                                                              
             
           
                                                  
                                                          
                                                             
                            
                                         
                                                              
             
           
     

           
                    
                                                                    
                                     
                      
                                           
                                     
         

                                                                    
                                     
                            
                     
         

                       
                                
                   
                                                   
              
          

                                      
                       
                            
                                                             
              
                                                               
                                                         
                                                                  
                                                      
               
           
                                                  
                                                     
                                                
           
     
 
