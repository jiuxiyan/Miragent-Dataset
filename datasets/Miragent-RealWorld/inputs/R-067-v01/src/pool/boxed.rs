//! `std::boxed::Box`-like API on top of a lock-free memory pool
//!
//! # Example usage
//!
       
                               
                                                           
   
                               
   
                                                                     
                                          
   
                                                                                  
                                                     
                                                           
                                             
      
   
                                       
                            
   
                                    
                                                
   
                           
                
                          
   
                                                                             
                                 
                          
   
                                            
                             
                                                           
                                             
       
   
                                                         
                                         
                       
                                 
   
                                                          
                                 
                          
   
                                                                
                
   
                                      
                                 
   
                         
       
//!
//! # Array block initialization
//!
//! You can create a static variable that contains an array of memory blocks and give all the blocks
//! to the `BoxPool`. This requires an intermediate `const` value as shown below:
//!
       
                               
                                                    
   
                               
   
                                   
   
                                                 
                                                        
                                                            
                                                                                    
                                                         
      
   
                         
                                
     
       

use core::{
    fmt,
    hash::{Hash, Hasher},
    mem::{ManuallyDrop, MaybeUninit},
    ops, ptr,
    ptr::{addr_of, addr_of_mut},
};
use stable_deref_trait::StableDeref;

use super::treiber::{NonNullPtr, Stack, UnionNode};

/// Creates a new `BoxPool` singleton with the given `$name` that manages the specified `$data_type`
///
/// For more extensive documentation see the [module level documentation](crate::pool::boxed)
#[macro_export]
macro_rules! box_pool {
    ($name:ident: $data_type:ty) => {
        pub struct $name;

        impl $crate::pool::boxed::BoxPool for $name {
            type Data = $data_type;

            fn singleton() -> &'static $crate::pool::boxed::BoxPoolImpl<$data_type> {
                // Even though the static variable is not exposed to user code, it is
                // still useful to have a descriptive symbol name for debugging.
                #[allow(non_upper_case_globals)]
                static $name: $crate::pool::boxed::BoxPoolImpl<$data_type> =
                    $crate::pool::boxed::BoxPoolImpl::new();

                &$name
            }
        }

        impl $name {
            /// Inherent method version of `BoxPool::alloc`
            #[allow(dead_code)]
            pub fn alloc(
                &self,
                value: $data_type,
            ) -> Result<$crate::pool::boxed::Box<$name>, $data_type> {
                <$name as $crate::pool::boxed::BoxPool>::alloc(value)
            }

            /// Inherent method version of `BoxPool::manage`
            #[allow(dead_code)]
            pub fn manage(&self, block: &'static mut $crate::pool::boxed::BoxBlock<$data_type>) {
                <$name as $crate::pool::boxed::BoxPool>::manage(block)
            }
        }
    };
}

/// A singleton that manages `pool::boxed::Box`-es
///
/// # Usage
///
/// Do not implement this trait yourself; instead use the `box_pool!` macro to create a type that
/// implements this trait.
///
/// # Semver guarantees
///
/// *Implementing* this trait is exempt from semver guarantees.
/// i.e. a new patch release is allowed to break downstream `BoxPool` implementations.
///
/// *Using* the trait, e.g. in generic code, does fall under semver guarantees.
pub trait BoxPool: Sized {
    /// The data type managed by the memory pool
    type Data: 'static;

    /// `box_pool!` implementation detail
    #[doc(hidden)]
    fn singleton() -> &'static BoxPoolImpl<Self::Data>;

    /// Allocate a new `Box` initialized to the given `value`
    ///
    /// `manage` should be called at least once before calling `alloc`
    ///
    /// # Errors
    ///
    /// The `Err`or variant is returned when the memory pool has run out of memory blocks
    fn alloc(value: Self::Data) -> Result<Box<Self>, Self::Data> {
        Ok(Box {
            node_ptr: Self::singleton().alloc(value)?,
        })
    }

    /// Add a statically allocated memory block to the memory pool
    fn manage(block: &'static mut BoxBlock<Self::Data>) {
        Self::singleton().manage(block);
    }
}

/// Like `std::boxed::Box` but managed by memory pool `P` rather than `#[global_allocator]`
pub struct Box<P>
where
    P: BoxPool,
{
    node_ptr: NonNullPtr<UnionNode<MaybeUninit<P::Data>>>,
}

impl<P> Box<P>
where
    P: BoxPool,
{
    /// Consumes the `Box`, returning the wrapped pointer
    pub fn into_raw(b: Self) -> *mut P::Data {
        let mut b = ManuallyDrop::new(b);
        // SAFETY: `b` is not dropped, so the pointer remains valid however caller must ensure that
        // eventually it is returned to the pool
        addr_of_mut!(**b)
    }

    /// Constructs a `Box<P>` from a raw pointer
    ///
    /// # Safety
    ///
    /// The `ptr` must have been allocated by the same `BoxPool` `P` that this `Box<P>` uses.
    pub unsafe fn from_raw(ptr: *mut P::Data) -> Self {
        // SAFETY: caller must guarantee that `ptr` is valid and was allocated by `P`
        debug_assert!(!ptr.is_null(), "Pointer must be non-null");

        // Calculate the offset of the `data` field within `UnionNode` (with the current layout
        // tha data is at the beginning so offset is zero, but this may change in the future)
        let uninit_union_node = MaybeUninit::<UnionNode<MaybeUninit<P::Data>>>::uninit();
        let data_ptr = unsafe { addr_of!((*uninit_union_node.as_ptr()).data) };
        let data_offset = (data_ptr as usize) - (uninit_union_node.as_ptr() as usize);
        let union_node_ptr = ptr
            .cast::<u8>()
            .sub(data_offset)
            .cast::<UnionNode<MaybeUninit<P::Data>>>();

        Self {
            node_ptr: NonNullPtr::from_ptr_unchecked(union_node_ptr),
        }
    }
}

impl<A> Clone for Box<A>
where
    A: BoxPool,
    A::Data: Clone,
{
    fn clone(&self) -> Self {
        A::alloc((**self).clone()).ok().expect("OOM")
    }
}

impl<A> fmt::Debug for Box<A>
where
    A: BoxPool,
    A::Data: fmt::Debug,
{
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        A::Data::fmt(self, f)
    }
}

impl<P> ops::Deref for Box<P>
where
    P: BoxPool,
{
    type Target = P::Data;

    fn deref(&self) -> &Self::Target {
        unsafe { &*self.node_ptr.as_ptr().cast::<P::Data>() }
    }
}

impl<P> ops::DerefMut for Box<P>
where
    P: BoxPool,
{
    fn deref_mut(&mut self) -> &mut Self::Target {
        unsafe { &mut *self.node_ptr.as_ptr().cast::<P::Data>() }
    }
}

unsafe impl<P> StableDeref for Box<P> where P: BoxPool {}

impl<A> fmt::Display for Box<A>
where
    A: BoxPool,
    A::Data: fmt::Display,
{
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        A::Data::fmt(self, f)
    }
}

impl<P> Drop for Box<P>
where
    P: BoxPool,
{
    fn drop(&mut self) {
        let node = self.node_ptr;

        unsafe { ptr::drop_in_place(node.as_ptr().cast::<P::Data>()) }

        unsafe { P::singleton().stack.push(node) }
    }
}

impl<A> Eq for Box<A>
where
    A: BoxPool,
    A::Data: Eq,
{
}

impl<A> Hash for Box<A>
where
    A: BoxPool,
    A::Data: Hash,
{
    fn hash<H>(&self, state: &mut H)
    where
        H: Hasher,
    {
        (**self).hash(state);
    }
}

impl<A> Ord for Box<A>
where
    A: BoxPool,
    A::Data: Ord,
{
    fn cmp(&self, other: &Self) -> core::cmp::Ordering {
        A::Data::cmp(self, other)
    }
}

impl<A, B> PartialEq<Box<B>> for Box<A>
where
    A: BoxPool,
    B: BoxPool,
    A::Data: PartialEq<B::Data>,
{
    fn eq(&self, other: &Box<B>) -> bool {
        A::Data::eq(self, other)
    }
}

impl<A, B> PartialOrd<Box<B>> for Box<A>
where
    A: BoxPool,
    B: BoxPool,
    A::Data: PartialOrd<B::Data>,
{
    fn partial_cmp(&self, other: &Box<B>) -> Option<core::cmp::Ordering> {
        A::Data::partial_cmp(self, other)
    }
}

unsafe impl<P> Send for Box<P>
where
    P: BoxPool,
    P::Data: Send,
{
}

unsafe impl<P> Sync for Box<P>
where
    P: BoxPool,
    P::Data: Sync,
{
}

/// `box_pool!` implementation detail
// newtype to avoid having to make field types public
#[doc(hidden)]
pub struct BoxPoolImpl<T> {
    stack: Stack<UnionNode<MaybeUninit<T>>>,
}

impl<T> BoxPoolImpl<T> {
    #[allow(clippy::new_without_default)]
    pub const fn new() -> Self {
        Self {
            stack: Stack::new(),
        }
    }

    fn alloc(&self, value: T) -> Result<NonNullPtr<UnionNode<MaybeUninit<T>>>, T> {
        if let Some(node_ptr) = self.stack.try_pop() {
            unsafe { node_ptr.as_ptr().cast::<T>().write(value) }

            Ok(node_ptr)
        } else {
            Err(value)
        }
    }

    fn manage(&self, block: &'static mut BoxBlock<T>) {
        let node: &'static mut _ = &mut block.node;

        // SAFETY: The node within a `BoxBlock` is always properly initialized for linking because
        // the only way for         client code to construct a `BoxBlock` is through
        // `BoxBlock::new`. The `NonNullPtr` comes from a         reference, so it is
        // guaranteed to be dereferencable. It is also unique because the `BoxBlock` itself
        //         is passed as a `&mut`
        unsafe { self.stack.push(NonNullPtr::from_static_mut_ref(node)) }
    }
}

unsafe impl<T> Sync for BoxPoolImpl<T> {}

/// A chunk of memory that a `BoxPool` singleton can manage
pub struct BoxBlock<T> {
    node: UnionNode<MaybeUninit<T>>,
}

impl<T> BoxBlock<T> {
    /// Creates a new memory block
    pub const fn new() -> Self {
        Self {
            node: UnionNode::unlinked(),
        }
    }
}

impl<T> Default for BoxBlock<T> {
    fn default() -> Self {
        Self::new()
    }
}

            
           
                                                                
                                        

                 

           
                                
                                  

                                                 
     

           
                                              
                                  

                            
                                                              
                                                 
          
                                

                                                      
     

           
                           
                                  

                            
                                                              
                                                 
          
                                

                                                

                    

                                                    
     

           
                                               
                                                        

                            

                                
                                
                                                      
             
         

                                       

                            
                                                                   
                                                 
          
                                

                                                            

                                                     

                    

                                                     
     

           
                              
                            
                           

                                      

                            
                                                                  
                                                 
          
                                

                                                           

                                            
                                           
     

           
                                             
                                                                            

                            

                                 
                                     
                                                                       
                    
             
         

                                       

                                 
                                                                   
                                                 
           
                                 
                                                                   
                                                 
           

                                                            
                                    

                                                                 

                                                        
                        
     

           
                                         
                                                                            

                            

                                 
                                     
                                                                       
                    
             
         

                                       

                                 
                                                                   
                                                 
           

                                                            

                                            
                                        
           

                                                     
                                 

                                                                                            
                                                                                         
                                                                     
     

           
                                               
                                                                            

                            

                                 
                                     
                                                                       
                        
             
         

                                       

                                 
                                                                   
                                                 
           
                                 
                                                                   
                                                 
           

                                                            

                                            
                                       
           

                                                     
                                 

                                                                 

                                             
                                              

                              
                               
     

           
                            
                             
                            
         

                                                                 
                                
                                
                                                              
             
         

                                       

                                 
                                                                   
                                                 
           

                                 
                                                                   
                                                 
           

                   
                                 
                                                      
                     
                          
                                
          
                                                              
                                  

         
                                                                            
                                                                
                                                      
                                       
         
                                                              

                                                                   
                               
                                                  
                 
                      
                                                        
                                              
                                   
     
 
