                                                       

#![cfg_attr(all(not(feature = "std"), not(test)), no_std)]

#![warn(missing_docs)]
#![warn(rustdoc::missing_doc_code_examples)]
#![warn(rust_2018_idioms)]

extern crate alloc;


#[cfg(all(not(feature = "std"), not(test)))]
extern crate core as std;


                                                 
#[derive(Debug)]
pub enum AlignedBoxError {
                                                                                   
    TooManyElements,
                                                                                      
    OutOfMemory,
                                                                       
    ZeroAlloc,
                                                  
    InvalidAlign
}

#[cfg(feature = "std")]
impl std::error::Error for AlignedBoxError {}

impl std::fmt::Display for AlignedBoxError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            AlignedBoxError::TooManyElements => write!(f, "Too many elements for a slice."),
            AlignedBoxError::OutOfMemory => write!(f, "Memory allocation failed. Out of memory?"),
            AlignedBoxError::ZeroAlloc => write!(f, "Zero byte allocations not supported."),
            AlignedBoxError::InvalidAlign => write!(f, "Invalid alignment. Alignment must be a power of 2"),
        }
    }
}

                                                                                                    
                                                                                               
                                   
pub struct AlignedBox<T: ?Sized> {
    container: std::mem::ManuallyDrop<alloc::boxed::Box<T>>,
    layout: alloc::alloc::Layout,
}

impl<T: ?Sized> std::ops::Deref for AlignedBox<T> {
    type Target = T;

    fn deref(&self) -> &T {
        &self.container
    }
}

impl<T: ?Sized> std::ops::DerefMut for AlignedBox<T> {
    fn deref_mut(&mut self) -> &mut T {
        &mut self.container
    }
}

impl<T: ?Sized> Drop for AlignedBox<T> {
    fn drop(&mut self) {
                  
                                                                                                    
        let container = unsafe { std::mem::ManuallyDrop::take(&mut self.container) };
        let ptr = alloc::boxed::Box::into_raw(container);
                  
                                                                                  
                                                                                    
        unsafe {
            std::ptr::drop_in_place(ptr);
            alloc::alloc::dealloc(ptr as *mut u8, self.layout);
        }
    }
}

impl<T: Clone + ?Sized> Clone for AlignedBox<T> {
    fn clone(&self) -> Self {
                  
                                                                               
        let ptr = unsafe { alloc::alloc::alloc(self.layout) as *mut T };
        if ptr.is_null() {
            panic!("Failed to allocate memory for a clone of AlignedBox");
        }

                  
                                                                                           
                                                                                            
                                          
        let mut b = unsafe { AlignedBox::<T>::from_raw_parts(ptr, self.layout) };

                                                                                                   
                                                                                         
                  
                                                                                             
                           
        unsafe { std::ptr::write(&mut *b, (**self.container).clone()) };

        b
    }
}

impl<T: ?Sized> AlignedBox<T> {
                                                                                            
                                                                                             
                                                                                                 
                                     
    pub fn into_raw_parts(mut from: AlignedBox<T>) -> (*mut T, alloc::alloc::Layout) {
                  
                                                                                                
        let container = unsafe { std::mem::ManuallyDrop::take(&mut from.container) };
        let ptr = alloc::boxed::Box::into_raw(container);
        let layout = from.layout;
        std::mem::forget(from);                                         
        (ptr, layout)
    }

                                                                                                  
                                                                                                
                                                                                               
                                                                                                
                   
       
                
                                                                                                  
                                                                                         
                   
    pub unsafe fn from_raw_parts(ptr: *mut T, layout: alloc::alloc::Layout) -> AlignedBox<T> {
        let container = std::mem::ManuallyDrop::new(alloc::boxed::Box::from_raw(ptr));
        AlignedBox::<T> { container, layout }
    }
}

impl<T> AlignedBox<T> {
    fn allocate(
        mut alignment: usize,
        nelems: usize,
    ) -> std::result::Result<(*mut T, alloc::alloc::Layout), AlignedBoxError>
    {
        if alignment < std::mem::align_of::<T>() {
            alignment = std::mem::align_of::<T>();
        }

        let left_operand = std::mem::size_of::<T>();
        let memsize: usize = left_operand * nelems;
        match memsize == 0 {
            true => {
                return Err(AlignedBoxError::ZeroAlloc);
            },
            false => (),
        }

        let layout = alloc::alloc::Layout::from_size_align(memsize, alignment).map_err(|_| AlignedBoxError::InvalidAlign)?;

                  
                                                                            
        let ptr = unsafe { alloc::alloc::alloc(layout) as *mut T };
        if ptr.is_null() {
            return Err(AlignedBoxError::OutOfMemory);
        }

        Ok((ptr, layout))
    }

                                                                                              
                                                                                           
                                                 
       
                 
                                                                      
           
                                    
       
                                               
           
    pub fn new(
        alignment: usize,
        value: T,
    ) -> std::result::Result<AlignedBox<T>, AlignedBoxError> {
        let (ptr, layout) = AlignedBox::<T>::allocate(alignment, 1)?;

                                                                                                    
                                                                                         
                  
                                                         
        unsafe { std::ptr::write(ptr, value) };

                  
                                                                                           
                                                                                            
                                          
        let b = unsafe { AlignedBox::<T>::from_raw_parts(ptr, layout) };

        Ok(b)
    }
}

impl<T> AlignedBox<[T]> {
                                                                                        
                
      
               
                                                                                      
                                                                                    
    #[allow(unused_unsafe)]                                               
    unsafe fn new_slice(
        alignment: usize,
        nelems: usize,
        initializer: impl Fn(*mut T),
    ) -> std::result::Result<AlignedBox<[T]>, AlignedBoxError> {
                                                                      
        let maxelems = (isize::MAX as usize) / std::mem::size_of::<T>();
        if nelems > maxelems {
            return Err(AlignedBoxError::TooManyElements);
        }

        let (ptr, layout) = AlignedBox::<T>::allocate(alignment, nelems)?;

                                                                                           
                             
        for i in 0..nelems {
            initializer(ptr.add(i));
        }

                  
                                                                                                  
                                                                      
                                                                             
                                                              
        let slice = unsafe { std::slice::from_raw_parts_mut(ptr, nelems) };

                  
                                                                                           
                                                                       
        let b = unsafe { AlignedBox::<[T]>::from_raw_parts(slice, layout) };

        Ok(b)
    }

                                                                                        
                                                                                     
                                                                                      
                             
      
               
                                                                                      
                                                                                    
    #[allow(unused_unsafe)]                                               
    unsafe fn realloc(
        &mut self,
        nelems: usize,
        initializer: impl Fn(*mut T),
    ) -> std::result::Result<(), AlignedBoxError> {
                                                                      
        let maxelems = (isize::MAX as usize) / std::mem::size_of::<T>();
        if nelems > maxelems {
            return Err(AlignedBoxError::TooManyElements);
        }

        let memsize: usize = std::mem::size_of::<T>() * nelems;
        if memsize == 0 {
            return Err(AlignedBoxError::ZeroAlloc);
        }

        let old_nelems = self.container.len();
        let new_layout = alloc::alloc::Layout::from_size_align(memsize, self.layout.align()).map_err(|_| AlignedBoxError::InvalidAlign)?;

                  
                                                                             
                                                                                         
        let b = unsafe { std::mem::ManuallyDrop::take(&mut self.container) };
        let ptr = alloc::boxed::Box::into_raw(b);

                                                              
        for i in nelems..old_nelems {
                      
                                                                               
                                                                                       
                                                                                  
            std::ptr::drop_in_place(&mut (*ptr)[i]);
        }

                  
                                                                          
                                                 
                                                            
                                                                                          
        let new_ptr =
            unsafe { alloc::alloc::realloc(ptr as *mut u8, self.layout, memsize) as *mut T };

        if new_ptr.is_null() {
                                                                                    

                                                                                  
                                                                   
            for i in nelems..old_nelems {
                initializer(&mut (*ptr)[i]);
            }

                      
                                                             
            let b = unsafe { alloc::boxed::Box::from_raw(ptr) };
            self.container = std::mem::ManuallyDrop::new(b);
            return Err(AlignedBoxError::OutOfMemory);
        }

                                                                         
                                                               
        for i in old_nelems..nelems {
            initializer(new_ptr.add(i));
        }

                                                           
                  
                                                                          
                                                                                              
                                                                       
        let slice = unsafe { std::slice::from_raw_parts_mut(new_ptr, nelems) };
                  
                                                                    
        let b = unsafe { alloc::boxed::Box::from_raw(slice) };
        self.container = std::mem::ManuallyDrop::new(b);
        self.layout = new_layout;

        Ok(())
    }
}

impl<T: Default> AlignedBox<[T]> {
                                                                                                   
                                                                                                  
                                                                                             
                                  
       
                 
                                                                                               
                                               
           
                                    
       
                                                                   
           
    pub fn slice_from_default(
        alignment: usize,
        nelems: usize,
    ) -> std::result::Result<AlignedBox<[T]>, AlignedBoxError> {
                  
                                                                                             
        let b = unsafe {
            AlignedBox::<[T]>::new_slice(alignment, nelems, |ptr: *mut T| {
                let d = T::default();                            

                                                                                           
                                                                           
                std::ptr::write(ptr, d)
            })?
        };

        Ok(b)
    }

                                                                                                   
                                                                                                  
                                                                                            
                                                                                                    
                                                                                                  
                                                         
       
                 
                                                                                                     
                                                        
           
                                    
       
                                                                                
                                     
           
    pub fn realloc_with_default(
        &mut self,
        nelems: usize,
    ) -> std::result::Result<(), AlignedBoxError> {
                  
                                                                                             
        unsafe {
            self.realloc(nelems, |ptr: *mut T| {
                let d = T::default();                            

                                                                                           
                                                                           
                std::ptr::write(ptr, d)
            })?
        };

        Ok(())
    }
}

impl<T: Copy> AlignedBox<[T]> {
                                                                                                   
                                                                                                 
                                                                                  
                                  
       
                 
                                                                                                   
                                
           
                                    
       
                                                                                       
    pub fn slice_from_value(
        alignment: usize,
        nelems: usize,
        value: T,
    ) -> std::result::Result<AlignedBox<[T]>, AlignedBoxError> {
                  
                                                                                             
        let b = unsafe {
            AlignedBox::<[T]>::new_slice(alignment, nelems, |ptr: *mut T| {
                                                                                           
                                                                      
                *ptr = value;
            })?
        };

        Ok(b)
    }

                                                                                                   
                                                                                                  
                                                                                            
                                                                                                  
                                                                                                  
                                                                             
       
                 
                                                                                                     
                         
           
                                    
       
                                                                                
                                         
           
    pub fn realloc_with_value(
        &mut self,
        nelems: usize,
        value: T,
    ) -> std::result::Result<(), AlignedBoxError> {
                  
                                                                                             
        unsafe {
            self.realloc(nelems, |ptr: *mut T| {
                                                                                           
                                                                      
                *ptr = value;
            })?
        };

        Ok(())
    }
}

            
           
                          
                                 

                  
                                                                                      
     

           
                    
                                                

                          
                                                                                               
                                            
          

                                    
                                                                             
                                                      
         
     

           
               
                                                

                                                                              

                               
                                                                            
                                    
         
     

                                                                                                   
                                                                                                  
                                  
                                   
           
             
               
                                                                                                  
                                                         
                                                 

                                     
                                           
                               

                                                         

                                                                                                 
                                          
                              
                                                                                      
                                              
         
                                          
     

           
                         
                                                

                                                                                            

                         
                               
                           
         
                       
                                      
                                                                           
                                         
             
         
                                
                                
                                                                           
             
         

                                   
                                      
                               
             
         

                                                               
                

                                                                                  
                                                                          

                                           
                                                                          

                
                                                                          
     

           
                   
                                                

                               

                                                                           
                                                                           
                                         
                                         
                                 
                          
                                             
                
                                             
         
     

           
                     
                                                

                                                                                                    
                           
                                                 
         
                               
                               
                     
                       
         
                  
                           
                                
                       
         
     

           
                   
                                                

                                       
                                   
                   
         

                                                                                            

                                             
                                                
                                    
                                                                                  
                 
             
         

                                                                                           
                                                          
                                              
                                        
         
     

           
                   
                                                

                              
                                                 
                                      
     

           
                   
                                                

                   
                                                 
                                                                    
                          
     

           
                             
                    
                                                

                                 
                           
                  
         

                                                               

                                     
                                                             
                                                          
                                                                           
                                                                   
     

           
                
                                                

                                                                
                                      

                                   

                  
                          

                             
                             
                                     
                                     
     

           
                               
                                           

                                                                                      
                        
                     
         

                                            

                        
                                
         
                                            
                         
                                  
         

                                           
                       
                                
         
     

           
                             
                                           

                                                                                       

                                             

                        
                                
         
                         
                                
         

                                           
                       
                                
         
     

           
                   
                 
                                           

                                                                                      
                        
                     
         

                                           
                       
                                
         
     

                                                                               
                                                                                                                
                                                         
           
             
                    
                                                        
                             

                  
                         
                              
                        
                   
                          
         

                                                          

                                  
                                                  
                                                                  

                                                 
                                                                      
                                                                  

                            
                                                                       
                                                                  

                 
                                                                      
                                                                  

                 
                                                  
                                                                  
     
 
