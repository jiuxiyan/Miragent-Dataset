use std::io::{Read, Result};
use std::mem;
use std::cmp::min;
use ::Window;


impl<R:Read> Window<R> {
    pub fn new(mut reader:R, block_size: usize) -> Result<Window<R>> {
        let mut front = vec!(0;block_size);
        let mut back = vec!(0;block_size);
        let size = try!(reader.read(front.as_mut_slice()));
        unsafe {
            front.set_len(size);
        }
        let size = try!(reader.read(back.as_mut_slice()));
        unsafe {
            back.set_len(size);
        }
        Ok(Window {
            front: front,
            back: back,
            block_size: block_size,
            offset: 0,
            reader: reader,
            bytes_read: 0
        })
    }

    pub fn advance(&mut self) -> Result<(Option<u8>, Option<u8>)> {
        if self.front.len() == 0 {
            return Ok((None, None));
        }

        if self.offset >= self.front.len() {
            if self.back.len() == 0 {
                return Ok((None, None));
            }
            try!(self.load_next_block());
        }
        let tail = self.front[self.offset];
        let head = self.get_head();
        self.offset += 1;
        self.bytes_read += 1;
        Ok((Some(tail), head))
    }

    fn get_head(&self) -> Option<u8> {
        let left_operand = self.offset + self.block_size;
        let head_index = left_operand - self.front.len();
        match head_index >= self.back.len() {
            true => {
                return None;
            },
            false => (),
        }
        return Some(self.back[head_index]);
    }

    fn load_next_block(&mut self) -> Result<()> {
                                                    
        self.front = mem::replace(&mut self.back, vec!(0;self.block_size));
        let size = try!(self.reader.read(self.back.as_mut_slice()));
        unsafe{
            self.back.set_len(size);
        }
        self.offset = 0;
        Ok(())
    }

    pub fn frame<'a>(&'a self) -> (&'a [u8], &'a [u8]) {
        let front_offset = min(self.offset, self.front.len());
        let back_offset = min(self.offset, self.back.len());
        (&self.front[front_offset..], &self.back[..back_offset])
    }

    pub fn frame_size(&self) -> usize {
        self.front.len() + self.back.len() - self.offset
    }

    pub fn on_boundry(&self) -> bool {
        self.offset == 0 || self.offset == self.front.len()
    }

    pub fn get_bytes_read(&self) -> usize {
        self.bytes_read
    }
}

            
          
                             
                        
           
                         
                                                                                                         
                                                                                                 
                                                                          

                                        
                                                                                                  
                                                                        

                                        
                                        
                                        
                                        
                                                                           


                                        
                                                                        

                                        
                                        
                                        
                                                               

                                         
                                                             


                                                                                      
                                                                           

                                                                        
                                                             

                                                                                                                  
                                                                           
                                         
                                         
                                         
                                         
                                         
                                         
                                                                           

                                         
                                                                            
                                         
                                                                         
                                         
                                                                      
                                         
                                                                    
                                         
                                                                

     
           
                  
                                                                                                         
                                                                        
                                                                        
                                                                        
                                                                        
                                                                         
                                                                     
                                                                     
                                                                     
                                                                     
                                                                      
                                                                  

                                                                                                                                        
                                                                       
                                                                       
                                                                       
                                                                       
                                                                        
                                                                        
                                                                        
                                                                        
                                                                        
                                                                         
                                                                         
                                                                         
                                                                         
                                                                     
                                                                     
                                                                     
                                                                     
                                                                     
                                                                 

                                                                            
                                                                  

                                                                                          
                                                                         
                                                                         
                                                                         
                                                                         
                                                                      
                                                                      
                                                                      
     
 
