                                                    
   
                                                                          
                                            

             

use core::{fmt, marker::PhantomData};

use rancor::Fallible;

#[doc(inline)]
pub use crate::niche::niching::DefaultNiche;
use crate::{Archive, Deserialize, Place, Portable, Serialize};

                                                      
   
                                                                               
                                         
   
                                                                       
                                                                                
                                                                               
                                       
   
                                                              
                                                                             
                                                                             
                                                                        
                                         
   
             
   
       
               
                                      
                                                              
                 
                                                            
                                                                   
      
   
                       
   
                                           
                                      
                                      
   
                                                                         
                                        
                                         
         
     
   
                                                 
         
                             
                          
     
                          
                        
                               
                                               
                                        
                                             
         
     
   
                                                                  
         
                             
                                           
     
                            
                                  
                                 
                                    
                                                    
         
     
   
                                              
                    
                                   
               
                                                           
               
     
   
                                       
   
                                                 
   
                  
                                                                       
                                             
                              
                                          
                              
   
                                                                                
                                          
                                  
                                               
                                  
       
pub trait ArchiveWith<F: ?Sized> {
                                             
    type Archived: Portable;
                                          
    type Resolver;

                                                                           
    fn resolve_with(
        field: &F,
        resolver: Self::Resolver,
        out: Place<Self::Archived>,
    );
}

                                              
   
                                       
pub trait SerializeWith<F: ?Sized, S: Fallible + ?Sized>:
    ArchiveWith<F>
{
                                                                 
    fn serialize_with(
        field: &F,
        serializer: &mut S,
    ) -> Result<Self::Resolver, S::Error>;
}

                                                
   
                                       
pub trait DeserializeWith<F: ?Sized, T, D: Fallible + ?Sized> {
                                                                     
    fn deserialize_with(field: &F, deserializer: &mut D)
        -> Result<T, D::Error>;
}

                                                      
   
                                                                             
                                       
#[repr(transparent)]
pub struct With<F: ?Sized, W> {
    _phantom: PhantomData<W>,
    field: F,
}

impl<F: ?Sized, W> With<F, W> {
                                                                          
    pub fn cast(field: &F) -> &Self {
                                                                              
                                                                 
        unsafe { ::core::mem::transmute::<&F, &Self>(field) }
    }
}

impl<F: ?Sized, W: ArchiveWith<F>> Archive for With<F, W> {
    type Archived = <W as ArchiveWith<F>>::Archived;
    type Resolver = <W as ArchiveWith<F>>::Resolver;

    fn resolve(&self, resolver: Self::Resolver, out: Place<Self::Archived>) {
        W::resolve_with(&self.field, resolver, out);
    }
}

impl<S, F, W> Serialize<S> for With<F, W>
where
    S: Fallible + ?Sized,
    F: ?Sized,
    W: SerializeWith<F, S>,
{
    fn serialize(
        &self,
        serializer: &mut S,
    ) -> Result<Self::Resolver, <S as Fallible>::Error> {
        W::serialize_with(&self.field, serializer)
    }
}

impl<T, D, F, W> Deserialize<T, D> for With<F, W>
where
    D: Fallible + ?Sized,
    F: ?Sized,
    W: DeserializeWith<F, T, D>,
{
    fn deserialize(
        &self,
        deserializer: &mut D,
    ) -> Result<T, <D as Fallible>::Error> {
        W::deserialize_with(&self.field, deserializer)
    }
}

                                                                             
                                                                                
                    
   
                                       
   
             
   
       
               
                                 
                
      
   
                      
                        
                                                                               
                                        
                                
                                                                                
                                        
                          
     
       
pub struct Map<T> {
    _phantom: PhantomData<T>,
}

                                                                        
                                                                               
                        
   
             
       
                                  
   
               
                                           
                
      
   
                      
                        
                                                                               
                        
                                                  
                                            
     
       
pub struct MapKV<K, V> {
    _phantom: PhantomData<(K, V)>,
}

                                           
pub struct Relaxed;

                                           
pub struct Acquire;

                                                           
pub struct SeqCst;

                                                                            
             
   
                                                                                
                                                                                
   
             
   
       
                                      
                                      
   
               
                                    
                
      
   
                                      
                      
                    
                                           
                     
     
       
#[derive(Debug)]
pub struct AtomicLoad<SO> {
    _phantom: PhantomData<SO>,
}

                                                 
   
                                                                          
                                             
   
             
   
       
                                      
   
                      
                        
                              
                   
     
       
#[derive(Debug)]
pub struct Inline;

                                                 
   
                                                                          
                          
   
             
   
       
                                     
   
                      
                    
                             
               
                             
               
     
       
#[derive(Debug)]
pub struct AsBox;

                                                              
   
                                                                               
   
                                                                               
                                             
   
             
   
       
                                           
   
                      
                        
                                   
                   
                                   
                   
     
       
#[derive(Debug)]
pub struct InlineAsBox;

                                                                
   
                                                                          
                                                                               
                                   
   
                                                                              
                                                  
   
             
   
       
                                            
   
                                        
   
                      
                        
                                
                            
                                
                      
                                
                           
     
       
#[derive(Debug)]
pub struct AsString;

                                                                   
   
                                                                  
   
                                                                                
          
                                                                    
                                                          
   
                                                                                
                                                                               
                                                                 
   
             
   
       
                         
   
                                    
   
                      
                    
                            
                      
     
       
#[derive(Debug)]
pub struct Lock;

                                                          
   
             
   
       
                         
   
                                       
   
                      
                        
                               
                        
     
       
#[derive(Debug)]
pub struct AsOwned;

                                                                            
          
   
                                                                        
                                                                                
                                 
   
                                                                           
                                                  
   
             
   
       
                                  
   
                                     
   
                      
                        
                             
                                     
                             
                         
     
       
#[derive(Debug)]
pub struct AsVec;

                                                 
   
                                                                               
                                                 
   
             
   
       
                           
   
                                               
   
                      
                         
                                
     
   
                      
                          
                             
                                
     
   
            
                                           
                                                  
      
       
#[derive(Debug)]
pub struct Niche;

                                                         
   
                                                                             
                                                                   
   
             
   
       
                           
   
               
                                    
                        
                          
      
   
                      
                         
                                    
                                   
     
   
                      
                          
                                       
                                    
                                      
                                   
     
   
            
                                           
                                                  
      
       
   
                                               
pub struct NicheInto<N: ?Sized>(PhantomData<N>);

impl<N: ?Sized> Default for NicheInto<N> {
    fn default() -> Self {
        Self(PhantomData)
    }
}

impl<N: ?Sized> fmt::Debug for NicheInto<N> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("NicheInto")
    }
}

                                                                           
                                                                     
   
             
   
       
               
                                
                           
      
   
                                 
                         
                                 
     
   
                                 
                          
                                       
                                 
     
   
                                 
                                
   
                                                    
                                                    
                                                    
                                            
   
                                                      
                                                      
                                                                     
              
       
   
                                               
pub struct MapNiche<W: ?Sized, N: ?Sized = DefaultNiche> {
    _map: PhantomData<W>,
    _niching: PhantomData<N>,
}

impl<W: ?Sized, N: ?Sized> Default for MapNiche<W, N> {
    fn default() -> Self {
        Self {
            _map: PhantomData,
            _niching: PhantomData,
        }
    }
}

impl<W: ?Sized, N: ?Sized> fmt::Debug for MapNiche<W, N> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("MapNiche")
    }
}

                                                                        
                                           
                                          
   
                                                                           
                                                                  
                                                                            
          
   
             
   
       
                                          
                              
   
                      
                    
                                  
                         
     
#[derive(Debug)]
pub struct AsUnixTime;

                                                                  
   
                                                                               
                                                                           
                                                                          
   
                                                                          
                                                                      
   
            
   
                                                                         
                                                                              
                                                                         
             
   
             
   
       
                                       
   
                                      
   
                      
                    
                              
                           
                              
                                        
     
       
#[derive(Debug)]
pub struct Unsafe;

                                             
   
                                                               
   
             
   
       
                                    
   
                      
                    
                            
               
     
       
#[derive(Debug)]
pub struct Skip;

                                                                  
#[derive(Debug)]
pub struct Unshare;

                                                              
   
                                                                               
                                             
   
             
   
       
                                  
   
               
                                        
                
      
   
                      
                        
                                               
                                 
     
       
#[derive(Debug)]
pub struct Identity;
