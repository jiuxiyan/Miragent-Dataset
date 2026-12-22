use crate::{
    c_string::{self, CString},
    len_type::LenType,
    string::{StringInner, StringStorage},
    vec::{VecInner, VecStorage},
    CapacityError,
};
use ufmt::uDisplay;
use ufmt_write::uWrite;

impl<LenT: LenType, S: StringStorage + ?Sized> uDisplay for StringInner<LenT, S> {
    #[inline]
    fn fmt<W>(&self, f: &mut ufmt::Formatter<'_, W>) -> Result<(), W::Error>
    where
        W: uWrite + ?Sized,
    {
        f.write_str(self.as_str())
    }
}

impl<LenT: LenType, S: StringStorage + ?Sized> uWrite for StringInner<LenT, S> {
    type Error = CapacityError;

    #[inline]
    fn write_str(&mut self, s: &str) -> Result<(), Self::Error> {
        self.push_str(s)
    }
}

impl<LenT: LenType, S: VecStorage<u8> + ?Sized> uWrite for VecInner<u8, LenT, S> {
    type Error = CapacityError;

    #[inline]
    fn write_str(&mut self, s: &str) -> Result<(), Self::Error> {
        self.extend_from_slice(s.as_bytes())
    }
}

impl<const N: usize, LenT: LenType> uWrite for CString<N, LenT> {
    type Error = c_string::ExtendError;

    #[inline]
    fn write_str(&mut self, s: &str) -> Result<(), Self::Error> {
        self.extend_from_bytes(s.as_bytes())
    }
}

            
           
                             

                                       

                     
                 
               
               
     

           
                               
                                                             
                                            
                                                    

                                          
     

           
                             
                    
                                       

                                        
                                                

                                                       
     

           
                                 
                                       
                                       
                                                
     

           
                          
                    
                                       

                                         
                                                

                                                        
     
 
