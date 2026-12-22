use FIELD_TERMINATOR;
use errors::*;
use misc;
use tag::Tag;

#[derive(Debug, Clone)]
pub struct Directory {
    pub entries: Vec<(Tag, usize, usize)>,
}

impl Directory {
    pub fn parse(input: &[u8]) -> Result<Directory> {
        let mut entries = Vec::with_capacity(16);
        for chunk in input.chunks(12) {
            if chunk.len() == 12 {
                let tag = Tag::from(&chunk[0..3]);
                let len = try!(misc::read_dec_4(&chunk[3..7]));
                let offset = try!(misc::read_dec_5(&chunk[7..12]));
                entries.push((tag, len, offset));
            } else if chunk.len() == 1 && chunk[0] == FIELD_TERMINATOR {
                break;
            } else {
                return Err(ErrorKind::UnexpectedEofInDirectory.into());
            }
        }
        Ok(Directory {
            entries: entries,
        })
    }
}

            
          
                 
                         

           
                                 
                                  
                                  
                                  
                                  
                                                
                                                    
                                     
                                                  
                                        
                                        
                                        
                                        
           
     

           
                                       
                                    
                                                    
                                        
     
 