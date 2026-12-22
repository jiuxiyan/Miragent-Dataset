                                                                          
                                      

                                                                               
                 

use crc64::crc64;
use std::io::{Read, Write};

                                                  
   
       
                      
                                     
   
                                  
                                  
                                   
   
                                    
                                                      
   
                                                               
                                                             
                              
       
pub struct CRC64Reader<T> {
    reader: T,
    crc64: u64,
}

impl<T> CRC64Reader<T>
where
    T: Read,
{
                            
    pub fn new(reader: T) -> Self {
        CRC64Reader { crc64: 0, reader }
    }
                                           
    pub fn checksum(&self) -> u64 {
        self.crc64
    }
}

impl<T> Read for CRC64Reader<T>
where
    T: Read,
{
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        let bytes_read = self.reader.read(buf)?;
        self.crc64 = crc64(self.crc64, &buf[..bytes_read]);
        Ok(bytes_read)
    }
}

                                                     
   
       
                       
                                     
   
                              
                                  
                                       
   
                                      
                                                      
   
                                                         
                                                             
                               
       
pub struct CRC64Writer<T> {
    writer: T,
    crc64: u64,
}

impl<T> CRC64Writer<T>
where
    T: Write,
{
                            
    pub fn new(writer: T) -> Self {
        CRC64Writer { crc64: 0, writer }
    }

                                           
    pub fn checksum(&self) -> u64 {
        self.crc64
    }
}

impl<T> Write for CRC64Writer<T>
where
    T: Write,
{
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        let bytes_written = self.writer.write(buf)?;
        self.crc64 = crc64(self.crc64, &buf[..bytes_written]);
        Ok(bytes_written)
    }

    fn flush(&mut self) -> std::io::Result<()> {
        self.writer.flush()
    }
}

            
           
                                                       

           
                       
                             
                                       
                                                      
                                        
                                               
                                             

                                 
                                           
                                                      
                                        
                                               
                                             
     

           
                        
                                      
                                       

                                       
                                                          
                                                       
                                                                 
                                                            
     

           
                         
                                  
                                      

                                           
                                                          
                                                            
                                    
                                                                 
                                                            
     
 
