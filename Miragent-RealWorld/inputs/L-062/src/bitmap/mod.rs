                                                                          
                                                      

                                                                                                  
                                                                                          
                                                                                             
                                                   

                                             
            

use std::fmt::Debug;

use crate::{GuestMemory, GuestMemoryRegion};

                                             
                                                    

                                                                           
pub trait WithBitmapSlice<'a> {
                                 
    type S: BitmapSlice;
}

                                                                                             
                                                                         
pub trait BitmapSlice: Bitmap + Clone + Debug + for<'a> WithBitmapSlice<'a, S = Self> {}

                                                                                          
                                                                                             
                       
   
                                                                                             
                                                                                     
                     
                                                                                             
                                                                                                  
pub trait Bitmap: for<'a> WithBitmapSlice<'a> {
                                                                                   
    fn mark_dirty(&self, offset: usize, len: usize);

                                                                
    fn dirty_at(&self, offset: usize) -> bool;

                                                                                        
                               
    fn slice_at(&self, offset: usize) -> <Self as WithBitmapSlice>::S;
}

                                                                                          
                                       

impl<'a> WithBitmapSlice<'a> for () {
    type S = Self;
}

impl BitmapSlice for () {}

impl Bitmap for () {
    fn mark_dirty(&self, _offset: usize, _len: usize) {}

    fn dirty_at(&self, _offset: usize) -> bool {
        false
    }

    fn slice_at(&self, _offset: usize) -> Self {}
}

                                                                

impl<'a, B> WithBitmapSlice<'a> for Option<B>
where
    B: WithBitmapSlice<'a>,
{
    type S = Option<B::S>;
}

impl<B: BitmapSlice> BitmapSlice for Option<B> {}

impl<B: Bitmap> Bitmap for Option<B> {
    fn mark_dirty(&self, offset: usize, len: usize) {
        if let Some(inner) = self {
            inner.mark_dirty(offset, len)
        }
    }

    fn dirty_at(&self, offset: usize) -> bool {
        if let Some(inner) = self {
            return inner.dirty_at(offset);
        }
        false
    }

    fn slice_at(&self, offset: usize) -> Option<<B as WithBitmapSlice>::S> {
        if let Some(inner) = self {
            return Some(inner.slice_at(offset));
        }
        None
    }
}

                                                                                      
                                       
pub type BS<'a, B> = <B as WithBitmapSlice<'a>>::S;

                                                                                      
                                                     
pub type MS<'a, M> = BS<'a, <<M as GuestMemory>::R as GuestMemoryRegion>::B>;

            
                      
                 

                        
                                 
                              
                            
                                    

                                       
                                    
                                                   

                                                                 
                                                                               
                                                              
     

                                                                 
                                                                               
                                                             
     

                                                                                         
                  
                                         
                
                                         
         
     

                                                                                           
                                         
                                          
                         
                                  
                              

                             
                                         

                                           
                                                  

                                              
                                                            
                                                  
     

                    
                              
                        
                        
     

                                                                                               
                                               
                                 
                          
                      
                                       
     

                                                                                                
                                                                                               
                                                   
                                                                            
                                 
                                 
                                                                                        
      
                                                                                      
                                                            
                                         
         
                                              
                          
                    
     
                                                                                     
                                                       
         

                                               
                                     
         

                           
                  
                      
                                
                             
                   
                                        
             
                          
         
                                                                        
                                                             
             

                                                  

                                                                         
                                                             
             

                  
         
     

                                                                                              
                                                                                            
                                                                                      
                                                                                               
                                   
                                                                                           
         
                                              
                          
                
                    
                                  
     
                                     
                                  

                       

                             
                           
                       
                                 
          

                                      

                        
                                                                
                                                                        
          
                  
                             

                              
                                                                
                                                        
          
                  
                             

                            
                                                                         
                                           
          
                  
                             

                            
                                                                
                       
                                                                             
                        
             
          
                  
                             

                                  
                                                                
                                                                     
                         
          
                  
                             

                        
                                                                         
                                                          
          
                  
     

                                                                                          
                                                                                              
                                                                                             
                                                                                                
                                    
                                                                   
                                                  
                         
                                          

                                                                     

                                                                           
                                                              

                                                   

                               
                            
                                  
                     
           

                                                              

                                                                                           
                                                                                               
                                                               
                   
                   
                                                            
                                                          
              
                                                        
                   
          
     

                                    
                                             
                                                   
         
                       
                     
     
                    
                                              
                         
                                          

                                                                          
                                                                

                                                                           
                                                              

                                              

                               
                            
                                   
                     
           

                                                              

                                                                             
                                                                            

                                                               
                                                                                          
                                        
                                                                                    
                                                                                 
                                         
                 
                        
              
                      

                        
          

                   
                 
                                
                                                 
                   
          
     

                                                           
                                   

                                  
                         
                                          

                                    
                                      

                                       
                                                               

                                                          
                                                          

                                                 

                                                                      
                                                           

                                                              
                                                                        
                         
                                                                        

                                                                           
                                                                          
                              
                                                                          
     
 
