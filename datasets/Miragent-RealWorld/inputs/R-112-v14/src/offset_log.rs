pub use bidir_iter::{BidirIterator, Forward};

use crate::flume_log::*;
use crate::iter_at_offset::IterAtOffset;
use crate::log_entry::LogEntry;
use buffered_offset_reader::{BufOffsetReader, OffsetRead, OffsetReadMut, OffsetWrite};
use byteorder::{BigEndian, ReadBytesExt};
use bytes::{BufMut, BytesMut};
use std::fs::{File, OpenOptions};
use std::io;
use std::io::{Seek, SeekFrom};
use std::marker::PhantomData;
use std::mem::size_of;
use std::path::Path;

#[derive(Debug, Fail)]
pub enum FlumeOffsetLogError {
    #[fail(display = "Incorrect framing values detected, log file might be corrupt")]
    CorruptLogFile {},

    #[fail(display = "The decode buffer passed to decode was too small")]
    DecodeBufferSizeTooSmall {},
}

pub struct OffsetLog<ByteType> {
    pub file: File,
    end_of_file: u64,
    last_offset: Option<u64>,
    tmp_buffer: BytesMut,
    byte_type: PhantomData<ByteType>,
}

                                                   
#[derive(Debug)]
pub struct Frame {
    pub offset: u64,
    pub data_size: usize,
}

impl Frame {
    fn data_start(&self) -> u64 {
        self.offset + size_of::<u32>() as u64
    }
}

#[derive(Debug)]
pub struct ReadResult {
    pub entry: LogEntry,
    pub next: u64,
}

impl<ByteType> OffsetLog<ByteType> {
    pub fn new<P: AsRef<Path>>(path: P) -> Result<OffsetLog<ByteType>, Error> {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .open(&path)?;

        OffsetLog::from_file(file)
    }

    pub fn open_read_only<P: AsRef<Path>>(path: P) -> Result<OffsetLog<ByteType>, Error> {
        let file = OpenOptions::new().read(true).open(&path)?;

        OffsetLog::from_file(file)
    }

    pub fn from_file(mut file: File) -> Result<OffsetLog<ByteType>, Error> {
        let file_length = file.seek(SeekFrom::End(0))?;

        let last_offset = if file_length > 0 {
            let frame = read_prev_frame::<ByteType, _>(file_length, |b, o| file.read_at(b, o))?;
            Some(frame.offset)
        } else {
            None
        };

        Ok(OffsetLog {
            file,
            end_of_file: file_length,
            last_offset,
            tmp_buffer: BytesMut::new(),
            byte_type: PhantomData,
        })
    }

    pub fn end(&self) -> u64 {
        self.end_of_file
    }

    pub fn read(&self, offset: u64) -> Result<ReadResult, Error> {
        read_next::<ByteType, _>(offset, &self.file)
    }

    pub fn append_batch<T: AsRef<[u8]>>(&mut self, buffs: &[T]) -> Result<Vec<u64>, Error> {
        let mut bytes = BytesMut::new();
        let mut offsets = Vec::<u64>::new();

        let new_end = buffs.iter().try_fold(self.end_of_file, |offset, buff| {
                                                                                            
                         
            offsets.push(offset);
            encode::<ByteType>(offset, &buff.as_ref(), &mut bytes)
        })?;

        offsets.last().map(|o| self.last_offset = Some(*o));

        self.file.write_at(&bytes, self.end_of_file)?;
        self.end_of_file = new_end;

        Ok(offsets)
    }

    pub fn iter(&self) -> Forward<OffsetLogIter<ByteType>> {
        OffsetLogIter::new(self.file.try_clone().unwrap()).forward_owned()
    }

    pub fn bidir_iter(&self) -> OffsetLogIter<ByteType> {
                                                                 
                                                  
        OffsetLogIter::new(self.file.try_clone().unwrap())
    }

    pub fn bidir_iter_at_offset(&self, offset: u64) -> OffsetLogIter<ByteType> {
        OffsetLogIter::with_starting_offset(self.file.try_clone().unwrap(), offset)
    }
}

impl<ByteType> FlumeLog for OffsetLog<ByteType> {
    fn get(&self, seq_num: u64) -> Result<Vec<u8>, Error> {
        self.read(seq_num).map(|r| r.entry.data)
    }

    fn latest(&self) -> Option<u64> {
        self.last_offset
    }

    fn append(&mut self, buff: &[u8]) -> Result<u64, Error> {
        self.tmp_buffer.clear();
        self.tmp_buffer
            .reserve(buff.len() + size_of_framing_bytes::<ByteType>());

        let offset = self.end_of_file;
        let new_end = encode::<ByteType>(offset, buff, &mut self.tmp_buffer)?;
        self.file.write_at(&self.tmp_buffer, offset)?;

        self.end_of_file = new_end;
        self.last_offset = Some(offset);
        Ok(offset)
    }

    fn clear(&mut self, _seq_num: u64) {
        unimplemented!();
    }
}

pub struct OffsetLogIter<ByteType> {
    reader: BufOffsetReader<File>,
    current: u64,
    next: u64,
    byte_type: PhantomData<ByteType>,
}

impl<ByteType> OffsetLogIter<ByteType> {
    pub fn new(file: File) -> OffsetLogIter<ByteType> {
        OffsetLogIter::with_starting_offset(file, 0)
    }

    pub fn with_starting_offset(file: File, offset: u64) -> OffsetLogIter<ByteType> {
        OffsetLogIter {
            reader: BufOffsetReader::new(file),
            current: offset,
            next: offset,
            byte_type: PhantomData,
        }
    }
}

impl<ByteType> IterAtOffset<Forward<OffsetLogIter<ByteType>>> for OffsetLog<ByteType> {
    fn iter_at_offset(&self, offset: u64) -> Forward<OffsetLogIter<ByteType>> {
        OffsetLogIter::with_starting_offset(self.file.try_clone().unwrap(), offset).forward_owned()
    }
}

impl<ByteType> BidirIterator for OffsetLogIter<ByteType> {
    type Item = LogEntry;

    fn next(&mut self) -> Option<Self::Item> {
        self.current = self.next;
        let r = read_next_mut::<u32, _>(self.current, &mut self.reader).ok()?;
        self.next = r.next;
        Some(r.entry)
    }

    fn prev(&mut self) -> Option<Self::Item> {
        self.next = self.current;
        let r = read_prev_mut::<u32, _>(self.current, &mut self.reader).ok()?;
        self.current = r.entry.offset;
        Some(r.entry)
    }
}

fn size_of_frame_tail<T>() -> usize {
    size_of::<u32>() + size_of::<T>()
}
fn size_of_framing_bytes<T>() -> usize {
    fn framing_len(word_bytes: usize, item_bytes: usize) -> usize { word_bytes * 2 + item_bytes }
    framing_len(size_of::<u32>(), size_of::<T>())
}

pub fn encode<T>(offset: u64, item: &[u8], dest: &mut BytesMut) -> Result<u64, Error> {
    let chunk_size = size_of_framing_bytes::<T>() + item.len();
    dest.reserve(chunk_size);
    dest.put_u32(item.len() as u32);
    dest.put_slice(&item);
    dest.put_u32(item.len() as u32);
    let next_offset = offset + chunk_size as u64;

    dest.put_uint(next_offset, size_of::<T>());
    Ok(next_offset)
}

pub fn validate_entry<T>(offset: u64, data_size: usize, rest: &[u8]) -> Result<u64, Error> {
    if rest.len() != data_size + size_of_frame_tail::<T>() {
        return Err(FlumeOffsetLogError::DecodeBufferSizeTooSmall {}.into());
    }

    let sz = (&rest[data_size..]).read_u32::<BigEndian>()? as usize;
    if sz != data_size {
        return Err(FlumeOffsetLogError::CorruptLogFile {}.into());
    }

    let next =
        (&rest[(data_size + size_of::<u32>())..]).read_uint::<BigEndian>(size_of::<T>())? as u64;

                                                             
                                                                         
    if next < offset + size_of::<u32>() as u64 + rest.len() as u64 {
        return Err(FlumeOffsetLogError::CorruptLogFile {}.into());
    }
    Ok(next)
}

pub fn read_next<ByteType, R: OffsetRead>(offset: u64, r: &R) -> Result<ReadResult, Error> {
    read_next_impl::<ByteType, _>(offset, |b, o| r.read_at(b, o))
}

pub fn read_next_mut<ByteType, R: OffsetReadMut>(
    offset: u64,
    r: &mut R,
) -> Result<ReadResult, Error> {
    read_next_impl::<ByteType, _>(offset, |b, o| r.read_at(b, o))
}

pub fn read_prev<ByteType, R: OffsetRead>(offset: u64, r: &R) -> Result<ReadResult, Error> {
    read_prev_impl::<ByteType, _>(offset, |b, o| r.read_at(b, o))
}

pub fn read_prev_mut<ByteType, R: OffsetReadMut>(
    offset: u64,
    r: &mut R,
) -> Result<ReadResult, Error> {
    read_prev_impl::<ByteType, _>(offset, |b, o| r.read_at(b, o))
}

fn read_next_impl<ByteType, F>(offset: u64, mut read_at: F) -> Result<ReadResult, Error>
where
    F: FnMut(&mut [u8], u64) -> io::Result<usize>,
{
    let frame = read_next_frame::<ByteType, _>(offset, &mut read_at)?;
    read_entry::<ByteType, _>(&frame, &mut read_at)
}

fn read_prev_impl<ByteType, F>(offset: u64, mut read_at: F) -> Result<ReadResult, Error>
where
    F: FnMut(&mut [u8], u64) -> io::Result<usize>,
{
    let frame = read_prev_frame::<ByteType, _>(offset, &mut read_at)?;
    read_entry::<ByteType, _>(&frame, &mut read_at)
}

fn read_next_frame<ByteType, F>(offset: u64, read_at: &mut F) -> Result<Frame, Error>
where
    F: FnMut(&mut [u8], u64) -> io::Result<usize>,
{
                                                                                      

    const HEAD_SIZE: usize = size_of::<u32>();

    let mut head_bytes = [0; HEAD_SIZE];
    let n = read_at(&mut head_bytes, offset)?;
    if n < HEAD_SIZE {
        return Err(FlumeOffsetLogError::DecodeBufferSizeTooSmall {}.into());
    }

    let data_size = (&head_bytes[..]).read_u32::<BigEndian>()? as usize;
    Ok(Frame { offset, data_size })
}

fn read_prev_frame<ByteType, F>(offset: u64, mut read_at: F) -> Result<Frame, Error>
where
    F: FnMut(&mut [u8], u64) -> io::Result<usize>,
{
    let tail_size = size_of_frame_tail::<ByteType>();                                  

                                                            
    let mut tmp = [0; size_of::<u32>() + size_of::<u64>()];
    if tmp.len() as u64 > offset {
        return Err(FlumeOffsetLogError::DecodeBufferSizeTooSmall {}.into());
    }

    let n = read_at(&mut tmp[..tail_size], offset - tail_size as u64)?;
    if n < tail_size {
        return Err(FlumeOffsetLogError::DecodeBufferSizeTooSmall {}.into());
    }

    let data_size = (&tmp[..]).read_u32::<BigEndian>()? as usize;
    if (data_size as u64) > offset {
        return Err(FlumeOffsetLogError::CorruptLogFile {}.into());
    }

    let data_start = offset - tail_size as u64 - data_size as u64;

    Ok(Frame {
        offset: data_start - size_of::<u32>() as u64,
        data_size,
    })
}

fn read_entry<ByteType, F>(frame: &Frame, read_at: &mut F) -> Result<ReadResult, Error>
where
    F: FnMut(&mut [u8], u64) -> io::Result<usize>,
{
                                                                                      
    let tail_size = size_of_frame_tail::<ByteType>();
    let to_read = frame.data_size + tail_size;

    let mut buf = Vec::with_capacity(to_read);
    unsafe { buf.set_len(to_read) };

    let n = read_at(&mut buf, frame.data_start())?;
    if n < to_read {
        return Err(FlumeOffsetLogError::DecodeBufferSizeTooSmall {}.into());
    }

    let next = validate_entry::<ByteType>(frame.offset, frame.data_size, &buf)?;

                                                                    
    buf.truncate(frame.data_size);

    Ok(ReadResult {
        entry: LogEntry {
            offset: frame.offset,
            data: buf,
        },
        next: next,
    })
}

                         
            
          
                                   
                             
                        

                                        

                          
                                 

                                            
                                                                 
     

           
                        
                                         
                                                  
                                                        

                                                                                
     

           
                            
                                         
                                                  
                                                        

                   
                     
                                                                          
         
     

           
                       
                                                  

                                                 
                                                                              
                      

                   
                     
              
                                                                                                 
                              
             
         
     

           
                           
                                                  

                                                 
                                                                              
                      

                   
                        
                                                                          
          
                   
                       
                                                                          
         
     

           
                 
                                                                                          

                                                        
                                      
                                                             
                                               
     

           
                     
                             
                                                                                    
          

                                                        
                                      
                                                             
                                               
     

           
                   
                             
                                                                                                   
                                                    
          

                                                         
                                       
                                                              
                                

                                                               
                                             
                                                                     
                                

                                                                          
                                             
                                                                     

                                                                       
                                       
                                                              
     

           
                       
                             
                                                                                                   
                                                                            
          

                                                         
                                       
                                                              
                                

                                                               
                                             
                                                                     
                                

                                                                          
                                             
                                                                     

                                                                       
                                       
                                                              
     

           
                                
                                                                                      
                                               

                            
     

           
                                     
                                      
                                               
                            
     

           
                                             
                                                                                          
                                               

                            
     

           
                                            
                                                                                          
                                               
                            
     

           
                           
                                                                     
                                            

                        
                   
                                                                       
                                                  
                                                                
                              
              
                      
                              
     

           
                         
                                                                                    
                                            

                        
                   
                                                                       
                                                  
                                                                
                              
              
                      
                              

                                                    
     

           
                                               
                                         

                                        
                                       
                                           
                              
                                          

                                           
                                               

                                                 
                                       
                                                            
                          
          
                              
              
     

           
                                                     
                                                

                                       

                         
                                     
         

                                               
                               
                                               
                                   
                                                             
                                            
                           
                                 
                                                                                 
                  
                                 
              
                                                                       
                                                  
                                           
                                                       
                          
                 
                              
              
                      
                              
              
     

           
                                                                  
                                               

                                                                                          

                                          
                   
                                                          
                       

                           
                   
                  
                                                     
                                                 
                                                  
                                           
                                                       
                          
                 
                              
              
                   

                           
              
     

           
                             
                                                                     

                          
                   
                    
                                
                                                 
                                                  
                                           
                                                       
                          
                 
                              
              
                   

                            
     

           
                                          
                                        
                            
                            
                            
                            

                                        
                                                      
                                                      
                                                      
                                                      
                                       
                                                      
                                                      
                                                      
                                                      
                                       
                                                      

                                    
                                                           

                                                      
                                                      
                                       
                                                      

                                    
                                              

                                     
                                                                 
                                                      

                                                                   
                                                       

                              
                                                                         
                                              

                              
                                                                         
                                               

                                             
                                            
                                            
                       
                              
                       
                                                       

              
     
 
