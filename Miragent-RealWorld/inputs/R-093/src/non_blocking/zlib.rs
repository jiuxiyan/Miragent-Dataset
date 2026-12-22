                                               
   
                                                                                  
   
              
       
                              
                                
                                              
   
               
                                                        
                                                               
                                                               
   
               
                                                      
                                      
                                                    
   
                                              
       
use byteorder::BigEndian;
use byteorder::ReadBytesExt;
use std::io::{self, Read};

use checksum;
use non_blocking::deflate;
use zlib::Header;

                                                 
#[derive(Debug)]
pub struct Decoder<R> {
    header: Option<Header>,
    reader: deflate::Decoder<R>,
    adler32: checksum::Adler32,
    eos: bool,
}
impl<R: Read> Decoder<R> {
                                     
       
                                             
       
                  
           
                          
                                                  
       
                                                                             
                                                              
       
                                                          
                                 
                                               
       
                                         
           
    pub fn new(inner: R) -> Self {
        Decoder {
            header: None,
            reader: deflate::Decoder::new(inner),
            adler32: checksum::Adler32::new(),
            eos: false,
        }
    }

                                              
       
                  
           
                                             
                                                  
       
                                                                             
                                                              
       
                                                          
                                                                 
                                              
           
    pub fn header(&mut self) -> io::Result<&Header> {
        if let Some(ref header) = self.header {
            Ok(header)
        } else {
            let header = self
                .reader
                .bit_reader_mut()
                .transaction(|r| Header::read_from(r.as_inner_mut()))?;
            self.header = Some(header);
            self.header()
        }
    }

                                                            
    pub fn as_inner_ref(&self) -> &R {
        self.reader.as_inner_ref()
    }

                                                          
    pub fn as_inner_mut(&mut self) -> &mut R {
        self.reader.as_inner_mut()
    }

                                                                
       
                  
           
                            
                                                  
       
                                                                             
                                                              
       
                                                               
                                                                     
           
    pub fn into_inner(self) -> R {
        self.reader.into_inner()
    }
}
impl<R: Read> Read for Decoder<R> {
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> {
        if self.header.is_none() {
            self.header()?;
        }
        if self.eos {
            Ok(0)
        } else {
            let read_size = self.reader.read(buf)?;
            if read_size == 0 {
                let adler32 = self
                    .reader
                    .bit_reader_mut()
                    .transaction(|r| r.as_inner_mut().read_u32::<BigEndian>())?;
                self.eos = true;
                                                                  
                                                                                      
                                                                                         
                if cfg!(not(fuzzing)) && adler32 != self.adler32.value() {
                    Err(invalid_data_error!(
                        "Adler32 checksum mismatched: value={}, expected={}",
                        self.adler32.value(),
                        adler32
                    ))
                } else {
                    Ok(0)
                }
            } else {
                self.adler32.update(&buf[..read_size]);
                Ok(read_size)
            }
        }
    }
}

            
          
                 
                
                                                 
                                       

                                                      
                                                               
                               
     
                                                          
                                                            
                                                       
                                      
     
                                       
                           
                                                               
                                                                   
           
     

                                             
                                                                                           
      
           
                       
                                            
                                                    
                                       
                                  
     

           
                               
                                                 
                                                            
                                                         
                                                              
                                                         
     

           
                                  
                                                 
                         
                                                                                             
                          
                                                         
                                                              
                                                         
     

                                                 
                                                                                                   
              
      
           
                           
                                    
                         
                                                                                              
                                                         
                                                              
                                                 
                                      
                                                         
     

           
                       
                                                         
                               
                                                                                                
                                                     
           
                               
                                                                                                  
                                                                                     
           
                               
                                                                                                  
                                                                                   
           
                               
                                                                                                  
                                                                                  
           
     
 
