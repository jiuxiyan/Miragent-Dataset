use core::convert::TryInto;

use alloc::string::ToString;

use crate::message::ReaderOptions;
use crate::message::ReaderSegments;
use crate::private::units::BYTES_PER_WORD;
use crate::Error;
use crate::Result;

use super::SEGMENTS_COUNT_LIMIT;

const U32_LEN_IN_BYTES: usize = core::mem::size_of::<u32>();

                                                                                                    
                                 
   
                                                                                              
                                                                                              
                            
   
                                
   
                                                                                              
                                                                                                    
                                                                                       
                                                                                                
                                                                                                               
pub enum NoAllocSliceSegments<'b> {
    SingleSegment { segment: &'b [u8] },
    MultipleSegments { message: &'b [u8] },
}

impl<'b> NoAllocSliceSegments<'b> {
                                                                                                                  
                                                                                                          
                                                             
       
                                                                                                               
                                                                                                      
    pub fn try_new(slice: &mut &'b [u8], options: ReaderOptions) -> Result<Self> {
        let mut remaining = *slice;

        verify_alignment(remaining.as_ptr())?;

        let segments_count = u32_to_segments_count(read_u32_le(&mut remaining)?)?;

        if segments_count >= SEGMENTS_COUNT_LIMIT {
            return Err(Error::failed(format!(
                "Too many segments: {}",
                segments_count
            )));
        }

        let mut total_segments_length_bytes = 0_usize;

        for _ in 0..segments_count {
            let segment_length_in_bytes =
                u32_to_segment_length_bytes(read_u32_le(&mut remaining)?)?;

            total_segments_length_bytes = total_segments_length_bytes
                .checked_add(segment_length_in_bytes)
                .ok_or_else(|| {
                    Error::failed(
                        "Message is too large; it's size cannot be represented in usize."
                            .to_string(),
                    )
                })?;
        }

                                                                                                   
                                                                                                      
                                                                                 
        if let Some(limit) = options.traversal_limit_in_words {
            let total_segments_length_words = total_segments_length_bytes / 8;
            if total_segments_length_words > limit {
                return Err(Error::failed(format!(
                    "Message has {} words, which is too large. To increase the limit on the \
                             receiving end, see capnp::message::ReaderOptions.",
                    total_segments_length_words
                )));
            }
        }

                                                                                                    
                                                    
        if segments_count % 2 == 0 {
            let _padding = read_u32_le(&mut remaining)?;
        }

        let expected_data_offset = calculate_data_offset(segments_count).ok_or_else(|| {
            Error::failed(
                "Message is too large; it's size cannot be represented in usize".to_string(),
            )
        })?;

        let consumed_bytes = slice.len() - remaining.len();

        assert_eq!(
            expected_data_offset, consumed_bytes,
            "Expected header size and actual header size must match, otherwise we have a bug in this code"
        );

                                                                                                       
                                                                                           
                                             
        if remaining.len() < total_segments_length_bytes {
            return Err(Error::failed(format!(
                "Message ends prematurely. Header claimed {} words, but message only has {} words.",
                total_segments_length_bytes / BYTES_PER_WORD,
                remaining.len() / BYTES_PER_WORD
            )));
        }

        let message_length = expected_data_offset + total_segments_length_bytes;
        let message = &slice[..message_length];

        *slice = &slice[message_length..];

        if segments_count == 1 {
            Ok(Self::SingleSegment {
                segment: &message[expected_data_offset..],
            })
        } else {
            Ok(Self::MultipleSegments { message })
        }
    }
}

impl<'b> ReaderSegments for NoAllocSliceSegments<'b> {
    fn get_segment(&self, idx: u32) -> Option<&[u8]> {
                                                                                                     
                                                                                                  
                                                                                     

        let idx: usize = idx.try_into().unwrap();

        match self {
            NoAllocSliceSegments::SingleSegment { segment } => {
                if idx == 0 {
                    Some(segment)
                } else {
                    None
                }
            }
            NoAllocSliceSegments::MultipleSegments { message } => {
                let mut buf = *message;

                let segments_count = u32_to_segments_count(read_u32_le(&mut buf).unwrap()).unwrap();

                if idx >= segments_count {
                    return None;
                }

                let mut segment_offset = calculate_data_offset(segments_count).unwrap();

                for _ in 0..idx {
                    segment_offset = segment_offset
                        .checked_add(
                            u32_to_segment_length_bytes(read_u32_le(&mut buf).unwrap()).unwrap(),
                        )
                        .unwrap();
                }

                let segment_length =
                    u32_to_segment_length_bytes(read_u32_le(&mut buf).unwrap()).unwrap();

                Some(&message[segment_offset..(segment_offset + segment_length)])
            }
        }
    }

    fn len(&self) -> usize {
                                                                                                     
                                                                                                 

        match self {
            NoAllocSliceSegments::SingleSegment { .. } => 1,
            NoAllocSliceSegments::MultipleSegments { mut message } => {
                u32_to_segments_count(read_u32_le(&mut message).unwrap()).unwrap()
            }
        }
    }
}

                                                         
   
                                                                                        
                                                     
   
                                                                                              
                     
fn verify_alignment(ptr: *const u8) -> Result<()> {
    if cfg!(feature = "unaligned") {
        return Ok(());
    }

    let ptr = ptr as usize;
    if ptr % BYTES_PER_WORD == 0 {
        Ok(())
    } else {
        Err(Error::failed(
            "Message was not aligned by 8 bytes boundary. \
            Either ensure that message is properly aligned or compile \
            `capnp` crate with \"unaligned\" feature enabled."
                .to_string(),
        ))
    }
}

                                                                                           
                                                           
fn read_u32_le(slice: &mut &[u8]) -> Result<u32> {
    if slice.len() < U32_LEN_IN_BYTES {
        return Err(Error::disconnected("Message ended too soon".to_string()));
    }

                                                                                              
                        
    let u32_buf: [u8; U32_LEN_IN_BYTES] = slice[..U32_LEN_IN_BYTES].try_into().unwrap();
    *slice = &slice[U32_LEN_IN_BYTES..];

    Ok(u32::from_le_bytes(u32_buf))
}

                                                                                                  
fn u32_to_segments_count(val: u32) -> Result<usize> {
                                                        
    let result: Option<usize> = val.try_into().ok();

                                                                                                
                                                                                               
                                                      
    let result = result.and_then(|v: usize| v.checked_add(1));

    result.ok_or_else(|| {
        Error::failed(
            "Cannot represent 4 byte length as `usize`. This may indicate that you are \
            running on 8 or 16 bit platform or message is too large."
                .to_string(),
        )
    })
}

                                                                                                  
fn u32_to_segment_length_bytes(val: u32) -> Result<usize> {
                                                        
    let length_in_words: Option<usize> = val.try_into().ok();

    let length_in_bytes = length_in_words.and_then(|l| l.checked_mul(BYTES_PER_WORD));

    length_in_bytes.ok_or_else(|| {
        Error::failed(
            "Cannot represent 4 byte segment length as usize. This may indicate that \
            you are running on 8 or 16 bit platform or segment is too large"
                .to_string(),
        )
    })
}

                                                                               
                         
                                                                       
   
                                                                                                
                                
fn calculate_data_offset(segments_count: usize) -> Option<usize> {
                                                    
                                           
      
                          
                                             
                                                                                     

                                                                               
    if segments_count == 0 {
        return None;
    }

    let mut data_offset = 0_usize;

    {
                                         
        let segments_count_len = U32_LEN_IN_BYTES;
        data_offset = data_offset.checked_add(segments_count_len)?;
    }

    {
                                   
        let segments_lengt_len = segments_count.checked_mul(U32_LEN_IN_BYTES)?;
        data_offset = data_offset.checked_add(segments_lengt_len)?;
    }

                                                                                          
                                                                                               
                                
    let padding_len = match data_offset % BYTES_PER_WORD {
        0 => 0,
        4 => 4,
        _ => unreachable!(
            "Mis-alignment by anything other than 4 should be impossible, this is a bug"
        ),
    };

    data_offset = data_offset.checked_add(padding_len)?;

                                                                              
    assert_eq!(
        data_offset % BYTES_PER_WORD,
        0,
        "data_offset after adding panic must be aligned by 8. \
            If it's not, it's a bug"
    );

    Some(data_offset)
}

            
           
                                             

                
                                                 
                                                                          
                             
      

                
                                                                                          
                             
      

                        

                                 
           
                                               
                              
                                              

                                                        
                                     
                                                        
         
     

                                      
           
                                
                                                     
                                     
                                                            
         
     

           
                           
                                                                      
                                               

                                                                            
                                                   
     

           
                                     
                                        
                                               

                                                        
                                                  
     

           
                                     
                                                         
                                                           
                                                                         
     

           
                                           
                                                               
                                                                       
     

           
                                                
                                                   

                                                      

                                                       
                                                       

                                                          
                                                          
     

                 
                                                                     
                                                
         
                                       
                                                    
                                                                         
                                 

                                                                                   

                                   
                                                                                                  

                             
                                  
                                                                                   
               

                                                   
                                                                      
                                                               
                                       
         

                                                                                                        
                                                                        

                                                              
                                                                                                         

                                                                                 

                                 

                                                                                   

                                   
                                                                                                  

                                                                
                                                             
                                                                                    
             

                       
                                                                              
                    
              
                                       
         
     

           
                                                        
                                                                                         
                             
                                                                               
                                                         

                                            
                                                                                

                                                                             
                                                          
     

           
                                                        
                             

                                                 
                                 
                                                                                             
                    

                                               
                                                                                             
                    

                                               
                           
                                                                                             
                    

                                                       
                                                                                             
                    
     

                 
                                                                                                        
                                                                       

                                                      
                                                                       

                                                                                 

                                 

                                                                                   

                                         
                               

                                   
                                                                                         

                                                
                                       
         

                                                               
                                                       
         
                                   
                                                      
                          
                                                                
                                          
                      
                             
                                                                

                                                                                 

                                 

                                                                                   

                                                   
                                                               

                                    
                                                                                     

                                                   
                                                                   

                                                                                                

                                                
                                       
         

                                                                                            
                                                                     
                                                                                                    

                                 

                                                                                   
                                         
                                      

                                                                                                        

                                            
                                                                                                      
                                           
                    
                                                    
             
                                       
         
     
 
