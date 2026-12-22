                                               
   
                                                                                  
   
              
       
                              
                                
                                              
   
               
                                                        
                                                               
                                                               
   
               
                                                      
                                      
                                                    
   
                                              
       
use std::io::{self, Read};

use checksum;
use gzip::{Header, Trailer};
use non_blocking::deflate;

                                                 
#[derive(Debug)]
pub struct Decoder<R> {
    header: Option<Header>,
    reader: deflate::Decoder<R>,
    crc32: checksum::Crc32,
    eos: bool,
}
impl<R: Read> Decoder<R> {
                                     
       
                                             
       
                  
           
                          
                                                  
       
                                                                                  
                                                                                   
                                                          
       
                                                          
                                 
                                               
       
                                         
           
    pub fn new(inner: R) -> Self {
        Decoder {
            header: None,
            reader: deflate::Decoder::new(inner),
            crc32: checksum::Crc32::new(),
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
                let trailer = self
                    .reader
                    .bit_reader_mut()
                    .transaction(|r| Trailer::read_from(r.as_inner_mut()))?;
                self.eos = true;
                                                                  
                                                                                      
                                                                                         
                if cfg!(not(fuzzing)) && trailer.crc32() != self.crc32.value() {
                    Err(invalid_data_error!(
                        "CRC32 mismatched: value={}, expected={}",
                        self.crc32.value(),
                        trailer.crc32()
                    ))
                } else {
                    Ok(0)
                }
            } else {
                self.crc32.update(&buf[..read_size]);
                Ok(read_size)
            }
        }
    }
}

            
          
                 
                      
                
                                                 

                                                      
                                                               
                               
     

           
                       
                                                 
                                                            
                                                         
                                                              
                                                         
     

           
                                                       
                                                                                             
                                                                                          
                                        
                                                                   
     

 
