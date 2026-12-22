                                                                             
  
                                                                               
                                                                                
                                                                               
                                                                            
                                                                        
                                                           
  
                                                                             
                                                      
  
                                                                             
                                                                           
                                                                              
                                                                         
                                                                                
                                                                            
                

                                                        
   
                                                                      
                                    

use core::marker::PhantomData;

use crate::any_pointer;
use crate::private::layout::PointerReader;
use crate::traits::Owned;
use crate::Result;

#[derive(Copy, Clone)]
#[repr(C, align(8))]
pub struct Reader<T> {
                  
    pub phantom: PhantomData<T>,

                  
    pub words: &'static [crate::Word],
}

impl<T> Reader<T>
where
    T: Owned,
{
                           
    pub fn get(&self) -> Result<<T as Owned>::Reader<'static>> {
        any_pointer::Reader::new(PointerReader::get_root_unchecked(
            self.words.as_ptr() as *const u8
        ))
        .get_as()
    }
}
