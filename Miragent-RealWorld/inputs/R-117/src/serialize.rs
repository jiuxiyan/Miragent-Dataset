                                                                             
                                  
  
                                                                               
                                                                                
                                                                               
                                                                            
                                                                        
                                                           
  
                                                                             
                                                      
  
                                                                             
                                                                           
                                                                              
                                                                         
                                                                                
                                                                            
                

                                             
                                                                                               
                                                                                          

mod no_alloc_slice_segments;
pub use no_alloc_slice_segments::NoAllocSliceSegments;

use crate::io::{Read, Write};
use alloc::string::ToString;
use alloc::vec::Vec;
use core::convert::TryInto;
use core::ops::Deref;

use crate::message;
use crate::private::units::BYTES_PER_WORD;
use crate::{Error, Result};

pub const SEGMENTS_COUNT_LIMIT: usize = 512;

                                                    
pub struct SliceSegments<'a> {
    words: &'a [u8],

                                                        
                                                           
    segment_indices: Vec<(usize, usize)>,
}

impl<'a> message::ReaderSegments for SliceSegments<'a> {
    fn get_segment(&self, id: u32) -> Option<&[u8]> {
        if id < self.segment_indices.len() as u32 {
            let (a, b) = self.segment_indices[id as usize];
            Some(&self.words[(a * BYTES_PER_WORD)..(b * BYTES_PER_WORD)])
        } else {
            None
        }
    }

    fn len(&self) -> usize {
        self.segment_indices.len()
    }
}

                                                                                                       
                                                                                                      
                                                         
   
                                                                                                          
                                                                                                 
pub fn read_message_from_flat_slice<'a>(
    slice: &mut &'a [u8],
    options: message::ReaderOptions,
) -> Result<message::Reader<SliceSegments<'a>>> {
    let all_bytes = *slice;
    let mut bytes = *slice;
    let orig_bytes_len = bytes.len();
    let segment_lengths_builder = match read_segment_table(&mut bytes, options)? {
        Some(b) => b,
        None => return Err(Error::failed("empty slice".to_string())),
    };
    let segment_table_bytes_len = orig_bytes_len - bytes.len();
    assert_eq!(segment_table_bytes_len % BYTES_PER_WORD, 0);
    let num_words = segment_lengths_builder.total_words();
    let body_bytes = &all_bytes[segment_table_bytes_len..];
    if num_words > (body_bytes.len() / BYTES_PER_WORD) {
        Err(Error::failed(format!(
            "Message ends prematurely. Header claimed {} words, but message only has {} words.",
            num_words,
            body_bytes.len() / BYTES_PER_WORD
        )))
    } else {
        *slice = &body_bytes[(num_words * BYTES_PER_WORD)..];
        Ok(message::Reader::new(
            segment_lengths_builder.into_slice_segments(body_bytes),
            options,
        ))
    }
}

                                                                                                       
                                                                                                      
                                                         
   
                                                                                                          
   
                                                                                                          
                                                                                                 
pub fn read_message_from_flat_slice_no_alloc<'a>(
    slice: &mut &'a [u8],
    options: message::ReaderOptions,
) -> Result<message::Reader<NoAllocSliceSegments<'a>>> {
    let segments = NoAllocSliceSegments::try_new(slice, options)?;

    Ok(message::Reader::new(segments, options))
}

                                                                                                          
                           
pub struct BufferSegments<T> {
    buffer: T,

                                       
    segment_table_bytes_len: usize,

                                                        
                                                           
    segment_indices: Vec<(usize, usize)>,
}

impl<T: Deref<Target = [u8]>> BufferSegments<T> {
                                                                                                                  
                                                                                                                 
                                                                                          
       
                                                                                                               
                                                                                                      
    pub fn new(buffer: T, options: message::ReaderOptions) -> Result<Self> {
        let mut segment_bytes = &*buffer;

        let segment_table = match read_segment_table(&mut segment_bytes, options)? {
            Some(b) => b,
            None => return Err(Error::failed("empty buffer".to_string())),
        };
        let segment_table_bytes_len = buffer.len() - segment_bytes.len();

        assert!(segment_table.total_words() * 8 <= buffer.len());
        let segment_indices = segment_table.to_segment_indices();
        Ok(Self {
            buffer,
            segment_table_bytes_len,
            segment_indices,
        })
    }

    pub fn into_buffer(self) -> T {
        self.buffer
    }
}

impl<T: Deref<Target = [u8]>> message::ReaderSegments for BufferSegments<T> {
    fn get_segment(&self, id: u32) -> Option<&[u8]> {
        if id < self.segment_indices.len() as u32 {
            let (a, b) = self.segment_indices[id as usize];
            Some(
                &self.buffer[(self.segment_table_bytes_len + a * BYTES_PER_WORD)
                    ..(self.segment_table_bytes_len + b * BYTES_PER_WORD)],
            )
        } else {
            None
        }
    }

    fn len(&self) -> usize {
        self.segment_indices.len()
    }
}

                                                                                              
                                                     
pub struct OwnedSegments {
                                                              
                                                           
    segment_indices: Vec<(usize, usize)>,

    owned_space: Vec<crate::Word>,
}

impl core::ops::Deref for OwnedSegments {
    type Target = [u8];
    fn deref(&self) -> &[u8] {
        crate::Word::words_to_bytes(&self.owned_space[..])
    }
}

impl core::ops::DerefMut for OwnedSegments {
    fn deref_mut(&mut self) -> &mut [u8] {
        crate::Word::words_to_bytes_mut(&mut self.owned_space[..])
    }
}

impl crate::message::ReaderSegments for OwnedSegments {
    fn get_segment(&self, id: u32) -> Option<&[u8]> {
        if id < self.segment_indices.len() as u32 {
            let (a, b) = self.segment_indices[id as usize];
            Some(&self[(a * BYTES_PER_WORD)..(b * BYTES_PER_WORD)])
        } else {
            None
        }
    }

    fn len(&self) -> usize {
        self.segment_indices.len()
    }
}

                                                                           
pub struct SegmentLengthsBuilder {
    segment_indices: Vec<(usize, usize)>,
    total_words: usize,
}

impl SegmentLengthsBuilder {
                                                                                            
                                                                                                          
                                 
    pub fn with_capacity(capacity: usize) -> Self {
        Self {
            segment_indices: Vec::with_capacity(capacity),
            total_words: 0,
        }
    }

                                                                                                          
                                
    pub fn push_segment(&mut self, length_in_words: usize) {
        self.segment_indices
            .push((self.total_words, self.total_words + length_in_words));
        self.total_words += length_in_words;
    }

                                                                                                  
                     
    pub fn into_owned_segments(self) -> OwnedSegments {
        let owned_space = crate::Word::allocate_zeroed_vec(self.total_words);
        OwnedSegments {
            segment_indices: self.segment_indices,
            owned_space,
        }
    }

                                                                                                   
    pub fn into_slice_segments(self, slice: &[u8]) -> SliceSegments {
        assert!(self.total_words * BYTES_PER_WORD <= slice.len());
        SliceSegments {
            words: slice,
            segment_indices: self.segment_indices,
        }
    }

                                                                     
    pub fn total_words(&self) -> usize {
        self.total_words
    }

                                                                                                       
                                                       
    pub fn to_segment_indices(self) -> Vec<(usize, usize)> {
        self.segment_indices
    }
}

                                                                       
   
                                                                     
pub fn read_message<R>(
    mut read: R,
    options: message::ReaderOptions,
) -> Result<message::Reader<OwnedSegments>>
where
    R: Read,
{
    let owned_segments_builder = match read_segment_table(&mut read, options)? {
        Some(b) => b,
        None => return Err(Error::failed("Premature end of file".to_string())),
    };
    read_segments(
        &mut read,
        owned_segments_builder.into_owned_segments(),
        options,
    )
}

                                                                                               
                                                                                               
                                             
pub fn try_read_message<R>(
    mut read: R,
    options: message::ReaderOptions,
) -> Result<Option<message::Reader<OwnedSegments>>>
where
    R: Read,
{
    let owned_segments_builder = match read_segment_table(&mut read, options)? {
        Some(b) => b,
        None => return Ok(None),
    };
    Ok(Some(read_segments(
        &mut read,
        owned_segments_builder.into_owned_segments(),
        options,
    )?))
}

                                                                                      
                                             
   
                                                                      
                                                        
fn read_segment_table<R>(
    read: &mut R,
    options: message::ReaderOptions,
) -> Result<Option<SegmentLengthsBuilder>>
where
    R: Read,
{
                                                                                   
    let mut buf: [u8; 8] = [0; 8];
    {
        let n = read.read(&mut buf[..])?;
        if n == 0 {
                                            
            return Ok(None);
        } else if n < 8 {
            read.read_exact(&mut buf[n..])?;
        }
    }

    let segment_count = u32::from_le_bytes(buf[0..4].try_into().unwrap()).wrapping_add(1) as usize;

    if segment_count >= SEGMENTS_COUNT_LIMIT {
        return Err(Error::failed(format!(
            "Too many segments: {}",
            segment_count
        )));
    } else if segment_count == 0 {
        return Err(Error::failed(format!(
            "Too few segments: {}",
            segment_count
        )));
    }

    let mut segment_lengths_builder = SegmentLengthsBuilder::with_capacity(segment_count);
    segment_lengths_builder
        .push_segment(u32::from_le_bytes(buf[4..8].try_into().unwrap()) as usize);
    if segment_count > 1 {
        if segment_count < 4 {
            read.read_exact(&mut buf)?;
            for idx in 0..(segment_count - 1) {
                let segment_len =
                    u32::from_le_bytes(buf[(idx * 4)..(idx + 1) * 4].try_into().unwrap()) as usize;
                segment_lengths_builder.push_segment(segment_len);
            }
        } else {
            let mut segment_sizes = vec![0u8; (segment_count & !1) * 4];
            read.read_exact(&mut segment_sizes[..])?;
            for idx in 0..(segment_count - 1) {
                let segment_len =
                    u32::from_le_bytes(segment_sizes[(idx * 4)..(idx + 1) * 4].try_into().unwrap())
                        as usize;
                segment_lengths_builder.push_segment(segment_len);
            }
        }
    }

                                                                                               
                                                                                                  
                                                                             
    if let Some(limit) = options.traversal_limit_in_words {
        if segment_lengths_builder.total_words() > limit {
            return Err(Error::failed(format!(
                "Message has {} words, which is too large. To increase the limit on the \
                         receiving end, see capnp::message::ReaderOptions.",
                segment_lengths_builder.total_words()
            )));
        }
    }

    Ok(Some(segment_lengths_builder))
}

                               
fn read_segments<R>(
    read: &mut R,
    mut owned_segments: OwnedSegments,
    options: message::ReaderOptions,
) -> Result<message::Reader<OwnedSegments>>
where
    R: Read,
{
    read.read_exact(&mut owned_segments[..])?;
    Ok(crate::message::Reader::new(owned_segments, options))
}

                                                                                       
pub fn write_message_to_words<A>(message: &message::Builder<A>) -> Vec<u8>
where
    A: message::Allocator,
{
    flatten_segments(&*message.get_segments_for_output())
}

                                                                                    
                                                              
pub fn write_message_segments_to_words<R>(message: &R) -> Vec<u8>
where
    R: message::ReaderSegments,
{
    flatten_segments(message)
}

fn flatten_segments<R: message::ReaderSegments + ?Sized>(segments: &R) -> Vec<u8> {
    let word_count = compute_serialized_size(segments);
    let segment_count = segments.len();
    let table_size = segment_count / 2 + 1;
    let mut result = Vec::with_capacity(word_count);
    result.resize(table_size * BYTES_PER_WORD, 0);
    {
        let mut bytes = &mut result[..];
        write_segment_table_internal(&mut bytes, segments).expect("Failed to write segment table.");
    }
    for i in 0..segment_count {
        let segment = segments.get_segment(i as u32).unwrap();
        result.extend(segment);
    }
    result
}

                                           
   
                                                                                                 
               
pub fn write_message<W, A>(mut write: W, message: &message::Builder<A>) -> Result<()>
where
    W: Write,
    A: message::Allocator,
{
    let segments = message.get_segments_for_output();
    write_segment_table(&mut write, &segments)?;
    write_segments(&mut write, &segments)
}

                                                                           
                                                              
pub fn write_message_segments<W, R>(mut write: W, segments: &R) -> Result<()>
where
    W: Write,
    R: message::ReaderSegments,
{
    write_segment_table_internal(&mut write, segments)?;
    write_segments(&mut write, segments)
}

fn write_segment_table<W>(write: &mut W, segments: &[&[u8]]) -> Result<()>
where
    W: Write,
{
    write_segment_table_internal(write, segments)
}

                                      
   
                                                 
fn write_segment_table_internal<W, R>(write: &mut W, segments: &R) -> Result<()>
where
    W: Write,
    R: message::ReaderSegments + ?Sized,
{
    let mut buf: [u8; 8] = [0; 8];
    let segment_count = segments.len();

                                                                                    
    buf[0..4].copy_from_slice(&(segment_count as u32 - 1).to_le_bytes());
    buf[4..8].copy_from_slice(
        &((segments.get_segment(0).unwrap().len() / BYTES_PER_WORD) as u32).to_le_bytes(),
    );
    write.write_all(&buf)?;

    if segment_count > 1 {
        if segment_count < 4 {
            for idx in 1..segment_count {
                buf[(idx - 1) * 4..idx * 4].copy_from_slice(
                    &((segments.get_segment(idx as u32).unwrap().len() / BYTES_PER_WORD) as u32)
                        .to_le_bytes(),
                );
            }
            if segment_count == 2 {
                for b in &mut buf[4..8] {
                    *b = 0
                }
            }
            write.write_all(&buf)?;
        } else {
            let mut buf = vec![0; (segment_count & !1) * 4];
            for idx in 1..segment_count {
                buf[(idx - 1) * 4..idx * 4].copy_from_slice(
                    &((segments.get_segment(idx as u32).unwrap().len() / BYTES_PER_WORD) as u32)
                        .to_le_bytes(),
                );
            }
            if segment_count % 2 == 0 {
                let start_idx = buf.len() - 4;
                for b in &mut buf[start_idx..] {
                    *b = 0
                }
            }
            write.write_all(&buf)?;
        }
    }
    Ok(())
}

                               
fn write_segments<W, R: message::ReaderSegments + ?Sized>(write: &mut W, segments: &R) -> Result<()>
where
    W: Write,
{
    for i in 0.. {
        if let Some(segment) = segments.get_segment(i) {
            write.write_all(segment)?;
        } else {
            break;
        }
    }
    Ok(())
}

fn compute_serialized_size<R: message::ReaderSegments + ?Sized>(segments: &R) -> usize {
                 
    let len = segments.len();
    let mut size = (len / 2) + 1;
    for i in 0..len {
        let segment = segments.get_segment(i as u32).unwrap();
        size += segment.len() / BYTES_PER_WORD;
    }
    size
}

                                                                                         
                   
   
                                                                                           
                                                               
pub fn compute_serialized_size_in_words<A>(message: &crate::message::Builder<A>) -> usize
where
    A: crate::message::Allocator,
{
    compute_serialized_size(&message.get_segments_for_output())
}

            
              
                        

                                 

                                             

                
                                                                                         
                                                              
      
                       
                                       

                                                            
                                                                                  
         
                 
     
                                                   
                   
                                                                     
                                     
                                                               
                                                          
     

           
                         
                                 
                                                                         
                     
                        
     

           
                                  
                             

                   
             
                                         
                           
                          
          
                                     
                                                                            
                         
                          
                                                             
                                                                               
                    

                   
             
                                         
                           
                          
          
                                     
                                                                            
                         
                          
                                                             
                                                                               
                    

                   
             
                                         
                                       
                                       
                           
                         
          
                                     
                                                                            
                         
                          
                                                             
                   
                                 
                                                        
          
                    

                   
             
                                         
                                       
                                       
                           
                            
          
                                     
                                                                            
                         
                          
                                                               
                   
                                           
                                                        
          
                    

                   
             
                                         
                                         
                                         
                                       
                                         
                           
                         
          
                                     
                                                                            
                         
                          
                                                               
                   
                                                             
                                                        
          
                    
     

                     
         
                
     
                 
                   
     

                               
         
                
     
                                                                    
                                      
                                    
                    
                                                      
             
         
     

           
                                           
                                                                                    
                                      
                   
             
                                         
                           
                          
          
                                                         
                          
                                
                       
              
                                          
         
                 
                  
                                                             
                                                                               
     

           
                                          
                             

                                                 
                                 
                                                                                           
                    

                                               
                                                                                           
                    

                                               
                           
                                                                                           
                    

                                                       
                                                                                           
                    
     

           
                                   
                             

                                 
                                                   
                                           

                                                              
                   
              
                                         
                          
                          
                    
          
                    

                                                              
                   
              
                                         
                          
                          
                    
          
                    

                                                                
                   
              
                                         
                            
                            
                    
          
                    

                                                                          
                   
              
                                         
                                       
                                       
                          
                         
                    
          
                    

                            
                     
                                                                  
         
                  
                   
              
                                         
                                           
                                       
                                           
                                       
                          
                         
                    
          
                    

                            
                     
              
                             
                           
                             
                           
                           
              
         
                  
                   
              
                                         
                                           
                                       
                                           
                                       
                          
                          
                    
          
                    
     

                                                                       
                 
                                                                           
                                                                    
                                              

                                                        
                                                                                              
                                                          

                                                                                  
                                                                                                           
               
         

                                                                                          
                                                                    
                                                              
                                                                         
                                         
                                                            
                                            
                                                                                                                
                                                                  
                                                          

                                                                                  
                                                                                                           
               
         
     

           
                                                      
                            
                                           
                                                                 
          

                                                   
                   
                                        
                                     

                                                            
                                                                                   
                               
                          
         
                                        
                     
                                                                                                  
                                            
                                                      
                                                           
                       
                         
                               
                                            
                                                   
              
         
     

           
                                                 
                            
                                         
                                                                 
          

                                                   
                   
                                        
                                     

                                                            
                                 
                        
                    
                                                                                            
                             
              
         
     

           
                                  
                                            
                                                    
         
                                                                  
                                                                    
                                                    
         

                                                                                                    
                                                                  
                   
                                                               
                                        
         
     
 
