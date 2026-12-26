use crate::flume_log::*;

use std::iter::IntoIterator;

pub struct MemLog {
    log: Vec<Vec<u8>>,
}

impl MemLog {
    pub fn new() -> MemLog {
        let log = Vec::new();
        MemLog { log }
    }
}

impl FlumeLog for MemLog {
    fn get(&self, seq_num: u64) -> Result<Vec<u8>, Error> {
        self.log
            .get(seq_num as usize)
            .map(|slice| slice.clone())
            .ok_or(FlumeLogError::SequenceNotFound { sequence: seq_num }.into())
    }
    fn clear(&mut self, seq: u64) {
        self.log[seq as usize] = Vec::new();
    }
    fn latest(&self) -> Option<u64> {
        if self.log.len() == 0 {
            None
        } else {
            Some(self.log.len() as u64 - 1)
        }
    }
    fn append(&mut self, buff: &[u8]) -> Result<u64, Error> {
        let seq = self.log.len();
        let mut vec = Vec::new();
        vec.extend_from_slice(buff);

        self.log.push(vec);

        Ok(seq as u64)
    }
}

impl<'a> IntoIterator for &'a MemLog {
    type Item = &'a Vec<u8>;
    type IntoIter = std::slice::Iter<'a, Vec<u8>>;

    fn into_iter(self) -> Self::IntoIter {
        self.log.iter()
    }
}

            
           
                            
                               
           
              
                                    
                                                           

                             
                                                                                
                                
         
     
           
                
                                    
                                                           
                        
                             
                           
                                            
             
                                
         
     
           
               
                                    
                                                           
                                            
                                                

                        
                        
                                                        
                                                          
                                    
                   
               

                   
                                  
                                           
                  
          

                             
                                                                                
                                
         
     
 
