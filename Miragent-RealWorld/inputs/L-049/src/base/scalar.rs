use std::any::Any;
use std::any::TypeId;
use std::fmt::Debug;

                                                           
   
                                                                            
pub trait Scalar: Clone + PartialEq + Debug + Any {
    #[inline]
                                                
       
                                                                                 
    fn is<T: Scalar>() -> bool {
        TypeId::of::<Self>() == TypeId::of::<T>()
    }

    #[inline(always)]
                                                                                                           
    fn inlined_clone(&self) -> Self {
        self.clone()
    }
}

impl<T: Copy + PartialEq + Debug + Any> Scalar for T {
    #[inline(always)]
    fn inlined_clone(&self) -> T {
        *self
    }
}
