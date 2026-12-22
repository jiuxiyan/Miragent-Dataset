use super::{BlockHashes, Diff, Window};
use std::io::{Read, Write, Result};
use std::collections::HashMap;
use crypto::md5::Md5;
use crypto::digest::Digest;
use byteorder::{NetworkEndian, ByteOrder};

                                                                      
   
                                                                          
                                                                           
struct RollingHash {
    a: u16,
    b: u16,
    block_size: u16
}

impl RollingHash {

                                                                    
                                                                                        
    pub fn new<'a, I: Iterator<Item=&'a u8>>(initial_data: I) -> RollingHash {

        let mut a:u16 = 0;
        let mut b:u16 = 0;
        let mut block_size: u16 = 0;
        for byte in initial_data {
            a = a.wrapping_add(*byte as u16);
            b = b.wrapping_add(a);
            block_size += 1;
        }
        RollingHash {
            a: a,
            b: b,
            block_size: block_size
        }
    }

                                            
    pub fn get_hash(&self) -> u32 {
        return (self.b as u32) << 16 | self.a as u32;
    }

                                                                                                 
                                        
                                                     
    pub fn roll_hash(&mut self, new_byte: Option<u8>, old_byte: u8) {
        self.a = self.a.wrapping_sub(old_byte as u16);
        self.b = self.b.wrapping_sub(((old_byte as u16).wrapping_mul(self.block_size as u16)) as u16);
        if let Some(new_byte) = new_byte {
            self.a = self.a.wrapping_add(new_byte as u16);
            self.b = self.b.wrapping_add(self.a);
        } else {
            self.block_size -= 1
        }
    }

                                                    
    pub fn hash_buffer(buffer: &[u8]) -> u32 {
        let mut a:u16 = 0;
        let mut b:u16 = 0;
        for byte in buffer {
            a = a.wrapping_add(*byte as u16);
            b = b.wrapping_add(a);

        }
        (b as u32) << 16 | a as u32
    }
}


impl BlockHashes {

                                                                             
                                                                                
       
                                                                                           
       
                                                                                        
    pub fn new<R: Read>(mut data_source: R, block_size: usize) -> Result<BlockHashes> {
        let mut block = vec![0;block_size];
        let mut hashes = HashMap::new();
        let mut block_index = 0;
        let mut strong_hasher = Md5::new();
        let mut total_size = 0;

        let mut read_size = try!(data_source.read(&mut block));
        while read_size > 0 {
            let weak_hash = RollingHash::hash_buffer(&block[..read_size]);

            let mut strong_hash:[u8;16] = [0;16];
            strong_hasher.reset();
            strong_hasher.input(&block[..read_size]);
            strong_hasher.result(&mut strong_hash);

            hashes.entry(weak_hash).or_insert(Vec::new()).push((block_index, strong_hash));

            block_index += 1;
            total_size += read_size;
            read_size = try!(data_source.read(&mut block));
        }
        Ok(BlockHashes {
            hashes: hashes,
            block_size: block_size,
            file_size: total_size
        })
    }

                                                                   
    pub fn empty(block_size: usize) -> BlockHashes {
        BlockHashes {
            hashes: HashMap::new(),
            block_size: block_size,
            file_size: 0
        }
    }

                                                                           
                                                                                          
       
                 
       
           
                               
                            
                                                                                               
                                                                                                 
                                                  
                                      
                                     
         
                         
                                      
                                     
         
                                                   
                                                                               
           
    pub fn diff_and_update<R: Read>(&mut self, new_data: R) -> Result<Diff> {
        use std::mem;
        let mut diffs = Diff::new();
        let mut window = try!(Window::new(new_data, self.block_size));
        let mut weak_hasher = RollingHash::new(window.frame().0.iter());
        let mut strong_hasher = Md5::new();
        let mut last_matching_block_index = -1;
        let mut insert_buffer = Vec::new();
        let mut new_hashes = HashMap::new();
        let mut current_block_index = 0;
        while window.frame_size() > 0 {

            if let Some(other_block_index) = self.check_match(&weak_hasher, &mut strong_hasher, &mut window, &mut last_matching_block_index) {
                                                                          
                if insert_buffer.len() > 0 {
                                                                                                                                 
                                                
                    diffs.add_insert(window.get_bytes_read() - insert_buffer.len(), mem::replace(&mut insert_buffer, Vec::new()));
                }
                                                                        
                if other_block_index as i32 > last_matching_block_index + 1 {
                    diffs.add_delete(window.get_bytes_read(), self.block_size * (other_block_index as i32 - last_matching_block_index - 1) as usize)
                }
                last_matching_block_index = other_block_index as i32;
                                                         
                for i in 0..self.block_size {
                    if window.on_boundry() {
                                                                                        
                        if window.frame_size() == 0 {
                            break;
                        }
                        let mut strong_hash:[u8;16] = [0;16];
                                                                                        
                                                                                 
                                         
                        if i != 0 {
                            let (front, back) = window.frame();
                            strong_hasher.reset();
                            strong_hasher.input(front);
                            strong_hasher.input(back);
                        }
                        strong_hasher.result(&mut strong_hash);

                        new_hashes.entry(weak_hasher.get_hash()).or_insert(Vec::new()).push((current_block_index, strong_hash));
                        current_block_index += 1;
                    }
                    let (tail, head) = try!(window.advance());
                    if let Some(tail) = tail {
                        weak_hasher.roll_hash(head, tail);
                    } else {
                        break;
                    }
                }
            } else {
                                          
                if window.on_boundry() {
                                                                              
                                                                                 
                                                                    
                    let mut strong_hash:[u8;16] = [0;16];
                    let (front, back) = window.frame();
                    strong_hasher.reset();
                    strong_hasher.input(front);
                    strong_hasher.input(back);
                    strong_hasher.result(&mut strong_hash);

                    new_hashes.entry(weak_hasher.get_hash()).or_insert(Vec::new()).push((current_block_index, strong_hash));
                    current_block_index += 1;
                }
                let (tail, head) = try!(window.advance());
                weak_hasher.roll_hash(head, tail.unwrap());
                insert_buffer.push(tail.unwrap());
            }
        }
        if insert_buffer.len() > 0 {
            diffs.add_insert(window.get_bytes_read() - insert_buffer.len(), insert_buffer);
        }
        let old_block_count = (self.file_size + self.block_size - 1) as i32 / self.block_size as i32;
        if last_matching_block_index + 1 < old_block_count {
            diffs.add_delete(window.get_bytes_read(), (self.file_size as i32 - (last_matching_block_index + 1) * self.block_size as i32) as usize);
        }
        self.hashes = new_hashes;
        self.file_size = window.get_bytes_read();
        Ok(diffs)
    }

                                                                                        
       
                                                                                                                 
    pub fn verify_unchanged<R: Read>(&self, data_source: &mut R) -> Result<bool> {
        let mut block = vec![0;self.block_size];
        let mut block_index = 0;
        let mut strong_hasher = Md5::new();
        let mut total_size = 0;

        let mut read_size = try!(data_source.read(&mut block));
        while read_size > 0 {
            let weak_hash = RollingHash::hash_buffer(&block[..read_size]);
            if let Some(entry) = self.hashes.get(&weak_hash) {
                let mut strong_hash:[u8;16] = [0;16];
                strong_hasher.reset();
                strong_hasher.input(&block[..read_size]);
                strong_hasher.result(&mut strong_hash);
                if !entry.contains(&(block_index, strong_hash)) {
                    return Ok(false);
                }
            }


            block_index += 1;
            total_size += read_size;
            read_size = try!(data_source.read(&mut block));
        }
        Ok(total_size == self.file_size)
    }

                                                                                     
                                                                     
    pub fn compress_to<W: Write>(&self, writer: &mut W) -> Result<()> {

        let mut int_buf = [0;4];
        NetworkEndian::write_u32(&mut int_buf, self.file_size as u32);
        try!(writer.write(&int_buf));
        NetworkEndian::write_u32(&mut int_buf, self.block_size as u32);
        try!(writer.write(&int_buf));
        let block_count = (self.file_size + self.block_size - 1) / self.block_size;
        let dummy_hash = [0u8;16];
        let mut sequential_hashes = Vec::with_capacity(block_count);
        sequential_hashes.resize(block_count, (0, &dummy_hash));
        for (weak_hash, entry) in self.hashes.iter() {
            for &(index, ref strong_hash) in entry.iter() {
                sequential_hashes[index] = (*weak_hash, strong_hash);
            }
        }
        for (weak, strong) in sequential_hashes {
            NetworkEndian::write_u32(&mut int_buf, weak);
            try!(writer.write(&int_buf));
            try!(writer.write(strong));
        }
        Ok(())
    }

                                                                                            
                                                      
    pub fn expand_from<R: Read>(reader: &mut R) -> Result<BlockHashes> {
        let mut int_buf = [0;4];
        let mut strong_hash = [0u8;16];
        try!(reader.read(&mut int_buf));
        let file_size = NetworkEndian::read_u32(&mut int_buf) as usize;
        try!(reader.read(&mut int_buf));
        let block_size = NetworkEndian::read_u32(&mut int_buf) as usize;
        let block_count = (file_size + block_size - 1) / block_size;
                                                               
        let mut hashes = HashMap::with_capacity(block_count);

        for block_index in 0..block_count {
            try!(reader.read(&mut int_buf));
            let weak_hash = NetworkEndian::read_u32(&mut int_buf);
            try!(reader.read(&mut strong_hash));
            hashes.entry(weak_hash).or_insert(Vec::new()).push((block_index, strong_hash));
        }
        Ok(BlockHashes {
            file_size: file_size,
            block_size: block_size,
            hashes: hashes
        })
    }

                                                                                                                              
       
                                                          
    fn check_match<R: Read>(&self, weak_hasher: &RollingHash, mut strong_hasher: &mut Md5, mut window: &Window<R>, last_matching_block_index: &mut i32) -> Option<usize> {
        if let Some(other_block_index) = self.hash_match(&weak_hasher, &mut strong_hasher, &mut window) {
            if other_block_index as i32 > *last_matching_block_index {
                return Some(other_block_index);
            }
        }
        None
    }

                                                                                       
       
                                                      
    fn hash_match<R: Read>(&self, weak_hasher: &RollingHash,  strong_hasher: &mut Md5, window: &Window<R>) -> Option<usize> {
        let mut new_result = [0;16];
        if let Some(matches) = self.hashes.get(&weak_hasher.get_hash()) {
            for &(index, strong_hash) in matches.iter() {
                strong_hasher.reset();
                let (front, back) = window.frame();
                strong_hasher.input(front);
                strong_hasher.input(back);
                strong_hasher.result(&mut new_result);
                if new_result == strong_hash {
                    return Some(index)
                }
            }
        }
        return None
    }
}

            
          
                                                          
                             
                          
                                  

                             
                                                                                                                                             
             
                                                                                                                                     
             
          
     

                                                                                                                               
                                                                                           
                                        
                                                                                                                                                   
             
                                                                                             
                                                                              
                                 
                                                                                                             
                                                                                       
                         
                                            
             
          
     

                                                                        
                                                                                                       
                                             
     

           
                             
                                                                       
                                                              
                                                           
                                                             
                                                          
                                                             
                                                    
                                                            
                                                 
                                                             
                                              
                                                             
                                           
                                                             
                                        
                                                          
                                      
                                                      
     
           
                           
                                     
                          
                                              
         
                                                        
                                                                   
                                       
                                                                   
                                  
                                                                  

     

           
                           
                                                                                
                  
                                                                  
                                                                  
                                                                  
                                                                  
                                                                  
                                                                  
                                                                  
                                                                            

                                                                                     
                                                                                                                                                       
                                                                                                                                                       
                                                                                                                                                       
                                                                                                                                                       
                                                                                                                                                       
                                                                                                                                                       
                                                                                                                                                       

                                        
                                    
                          
                         
           
     


           
                       
                        
                        
                                    
                                         

                  
     

           
                    
                                 
                       
                                 
                     

                  
     

           
                              
                        
                       
                                
                                    

                  
                                
                       
                                   
                                       
                           
                  
                                   
                       
                                   
                                       
                            
                  
     

           
                     
                                                        
                       
                                                            
                                  

                  
                                                        
                       
                                                             
                                  

                  
                                                        
                       
                                                                   
                                         

                  
                                                        
                       
                                                                            
                                 
                                 
                                         

                  
     

           
                            
                                                
                        
                                     
                     
                            
                  
     

           
                    
                                                        
                       
                                                
                     
                          
                  
                                                        
                       
                                                
                     
                           
                  
                                                        
                       
                                                
                     
                          
                  
                                                        
                       
                                
                     
                                   
                  

     

           
                                   
                                                        
                       
                                                     
                                  
                           
                  
                                                        
                       
                                                       
                                    
                           
                  
                                                        
                       
                                                               
                                                              
                            
                  

     
 
