#[cfg(target_has_atomic = "ptr")]
mod atomic;

use core::alloc::LayoutError;

use ptr_meta::{from_raw_parts_mut, Pointee};
use rancor::{Fallible, Source};

use crate::{
    alloc::{
        alloc::{alloc, handle_alloc_error},
        boxed::Box,
        rc,
    },
    de::{FromMetadata, Metadata, Pooling, PoolingExt as _, SharedPointer},
    rc::{ArchivedRc, ArchivedRcWeak, RcFlavor, RcResolver, RcWeakResolver},
    ser::{Sharing, Writer},
    traits::{ArchivePointee, LayoutRaw},
    Archive, ArchiveUnsized, Deserialize, DeserializeUnsized, Place, Serialize,
    SerializeUnsized,
};

// Rc

impl<T: ArchiveUnsized + ?Sized> Archive for rc::Rc<T> {
    type Archived = ArchivedRc<T::Archived, RcFlavor>;
    type Resolver = RcResolver;

    fn resolve(&self, resolver: Self::Resolver, out: Place<Self::Archived>) {
        ArchivedRc::resolve_from_ref(self.as_ref(), resolver, out);
    }
}

impl<T, S> Serialize<S> for rc::Rc<T>
where
    T: SerializeUnsized<S> + ?Sized + 'static,
    S: Fallible + Writer + Sharing + ?Sized,
    S::Error: Source,
{
    fn serialize(
        &self,
        serializer: &mut S,
    ) -> Result<Self::Resolver, S::Error> {
        ArchivedRc::<T::Archived, RcFlavor>::serialize_from_ref(
            self.as_ref(),
            serializer,
        )
    }
}

unsafe impl<T: LayoutRaw + Pointee + ?Sized> SharedPointer<T> for rc::Rc<T> {
    fn alloc(metadata: T::Metadata) -> Result<*mut T, LayoutError> {
        let layout = T::layout_raw(metadata)?;
        let data_address = if layout.size() > 0 {
            let ptr = unsafe { alloc(layout) };
            if ptr.is_null() {
                handle_alloc_error(layout);
            }
            ptr
        } else {
            crate::polyfill::dangling(&layout).as_ptr()
        };
        let ptr = from_raw_parts_mut(data_address.cast(), metadata);
        Ok(ptr)
    }

    unsafe fn from_value(ptr: *mut T) -> *mut T {
        let rc = rc::Rc::<T>::from(unsafe { Box::from_raw(ptr) });
        rc::Rc::into_raw(rc).cast_mut()
    }

    unsafe fn drop(ptr: *mut T) {
        drop(unsafe { rc::Rc::from_raw(ptr) });
    }
}

impl<T, D> Deserialize<rc::Rc<T>, D> for ArchivedRc<T::Archived, RcFlavor>
where
    T: ArchiveUnsized + LayoutRaw + Pointee + ?Sized + 'static,
    T::Archived: DeserializeUnsized<T, D>,
    T::Metadata: Into<Metadata> + FromMetadata,
    D: Fallible + Pooling + ?Sized,
    D::Error: Source,
{
    fn deserialize(&self, deserializer: &mut D) -> Result<rc::Rc<T>, D::Error> {
        let raw_shared_ptr =
            deserializer.deserialize_shared::<_, rc::Rc<T>>(self.get())?;
        unsafe {
            rc::Rc::<T>::increment_strong_count(raw_shared_ptr);
        }
        unsafe { Ok(rc::Rc::<T>::from_raw(raw_shared_ptr)) }
    }
}

impl<T, U> PartialEq<rc::Rc<U>> for ArchivedRc<T, RcFlavor>
where
    T: ArchivePointee + PartialEq<U> + ?Sized,
    U: ?Sized,
{
    fn eq(&self, other: &rc::Rc<U>) -> bool {
        self.get().eq(other.as_ref())
    }
}

// rc::Weak

impl<T: ArchiveUnsized + ?Sized> Archive for rc::Weak<T> {
    type Archived = ArchivedRcWeak<T::Archived, RcFlavor>;
    type Resolver = RcWeakResolver;

    fn resolve(&self, resolver: Self::Resolver, out: Place<Self::Archived>) {
        ArchivedRcWeak::resolve_from_ref(
            self.upgrade().as_ref().map(|v| v.as_ref()),
            resolver,
            out,
        );
    }
}

impl<T, S> Serialize<S> for rc::Weak<T>
where
    T: SerializeUnsized<S> + ?Sized + 'static,
    S: Fallible + Writer + Sharing + ?Sized,
    S::Error: Source,
{
    fn serialize(
        &self,
        serializer: &mut S,
    ) -> Result<Self::Resolver, S::Error> {
        ArchivedRcWeak::<T::Archived, RcFlavor>::serialize_from_ref(
            self.upgrade().as_ref().map(|v| v.as_ref()),
            serializer,
        )
    }
}

impl<T, D> Deserialize<rc::Weak<T>, D> for ArchivedRcWeak<T::Archived, RcFlavor>
where
    // Deserialize can only be implemented for sized types because weak pointers
    // to unsized types don't have `new` functions.
    T: ArchiveUnsized
        + LayoutRaw
        + Pointee // + ?Sized
        + 'static,
    T::Archived: DeserializeUnsized<T, D>,
    T::Metadata: Into<Metadata> + FromMetadata,
    D: Fallible + Pooling + ?Sized,
    D::Error: Source,
{
    fn deserialize(
        &self,
        deserializer: &mut D,
    ) -> Result<rc::Weak<T>, D::Error> {
        Ok(match self.upgrade() {
            None => rc::Weak::new(),
            Some(r) => rc::Rc::downgrade(&r.deserialize(deserializer)?),
        })
    }
}

            
           
                     
                                 

                
                                               
                
                           
                                       
                
          
              
                              
                                           
          
                 
                                         
                                                  
      

           
                       
                                                                        
                                                         
                     
                       
                       
         

                                 
                          
                              
                              
          

                                            
                                         

                                                                   
                    
                                                                  
             

                                        
                                        

                                                                   
                    
                                                                  
             

                                        
                                        

                                               
                                                                   
                           
                                  
             
                      

                                            
                                            
                       
                                               
                                              
              
                                                             
                                                             
                                                           
                                                           

                                          

                                            
                                            
                       
                                               
                                              
              
                                                             
                                                             
                                                           
                                                           
           
     

           
                           
                                                                    
                                                         
                          
                      
                      
         

                                 
                              
                              
                              
           
     

           
                                       
                                                                    
                                                         
                     
                            
                            
         

                                            
                                                                              
          
                          
                                
                        
          

                          
     

           
                                             
                                                                    
                                                         
                     
                         
                         
         

                                                                      
                                                                         
                          
                          
                                  
          

                          
     

           
                             
                                                  
                      
                     
                       
                         
         

                                 
                          
                              
                                      
          

                                                         

                      
                                                                      
                                    
                                                
                                                        

                                  
                                                                          

                                                                       
                
                                                              
         

                      
                                                                      
                                    
                                                
                                                        

                                  
                                                                          
                                                                       
                
                                            
                                                         
                             
         

                      
                                                                      
                                    
                                                
                                                        

                                           
                          
                                                                            
                          

                                        
                                                    
                                                           
                   
                                           
                                                             
          
                                                         
                                                           
                                                       
                                                         

                                      

                                        
                                                    
                                                           
                   
                                           
                                                             
          
                                                         
                                                           
                                                       
                                                         
     

           
                                 
                                       

                    
                        
                                   
          

                                                  
               
                  
                             
                                      
                                                 
              
                               
                             
                                                 
             
          
                   
                                  
                                  
                                                      
                                                       
                                                 
                
          
                      
                                
                             
         

                                                  
                      
                      
                             
         

                           
                                                                       
          

                                                      
     

              
                              
                                    
                                                                             
       
           
                                   
                                       

                    
                   
                        
                        
                                                        
          

                                       
               
                  
                                                                   
                               
                             
                                                 
              
                          
          
                        
                                                   
         

                          
                                                       
                                                                
                                                       
                                                                 
           
                                                                  
     
 
