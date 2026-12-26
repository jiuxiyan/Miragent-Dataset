#![deny(warnings)]
#![cfg_attr(feature = "hints", feature(core_intrinsics))]
                                                                      
                                                                      
                                
   
                                                              
                                                                     
                                                                     
                                                                    
                                                      
   
            
   
                                                                   
                                                                     
                                                                   
                                                                    
                           
   
                  
   
                                                                    
                                                                 
                                                                
                                                                     
                                            
   
             
   
                                                                       
                                                                        
                              
   
   
            
   
                                                       
   
                  
   
                                                                      
                                                                       
                             
   
                       
   
       
                  
                                                             
                                                                                    
       
   
                    
   
       
                  
                                                             
                                                                              
       
   
                            
   
       
                  
                          
   
                                                             
                                                                 
       

#[cfg(feature = "serde_impl")]
extern crate serde as serde_ext;
#[cfg(feature = "serde_impl")]
pub mod serde;

mod charutils;
#[macro_use]
mod macros;
mod error;
mod numberparse;
mod parsedjson;
mod portability;
mod stage1;
mod stage2;
mod stringparse;
mod utf8check;
pub mod value;

use crate::numberparse::Number;
use crate::portability::*;
use crate::stringparse::*;
#[cfg(target_arch = "x86")]
use std::arch::x86::*;
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;
use std::mem;
use std::str;

pub use crate::error::{Error, ErrorType};
pub use crate::value::*;

const SIMDJSON_PADDING: usize = mem::size_of::<__m256i>();

pub type Result<T> = std::result::Result<T, Error>;

pub struct Deserializer<'de> {
                                                                              
                                       
    input: &'de mut [u8],
                    
    strings: Vec<u8>,
    structural_indexes: Vec<u32>,
    idx: usize,
    counts: Vec<usize>,
    str_offset: usize,
    iidx: usize,
}

impl<'de> Deserializer<'de> {
    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn error(&self, error: ErrorType) -> Error {
        Error::new(self.idx, self.iidx, self.c() as char, error)
    }
                                                                            
                                                               
                                                                          
                                                                                
    pub fn from_slice(input: &'de mut [u8]) -> Result<Self> {
                                                                     
                                                                     
                                                  

        let len = input.len();

        let buf_start: usize = input.as_ptr() as *const () as usize;
        let needs_relocation = (buf_start + input.len()) % page_size::get() < SIMDJSON_PADDING;

        let s1_result: std::result::Result<Vec<u32>, ErrorType> = if needs_relocation {
            let mut data: Vec<u8> = Vec::with_capacity(len + SIMDJSON_PADDING);
            unsafe {
                data.set_len(len + 1);
                data.as_mut_slice()
                    .get_unchecked_mut(0..len)
                    .clone_from_slice(input);
                *(data.get_unchecked_mut(len)) = 0;
                data.set_len(len);
                Deserializer::find_structural_bits(&data)
            }
        } else {
            unsafe { Deserializer::find_structural_bits(input) }
        };
        let structural_indexes = match s1_result {
            Ok(i) => i,
            Err(t) => {
                return Err(Error::generic(t));
            }
        };

        let (counts, str_len) = match Deserializer::validate(input, &structural_indexes) {
            Ok(ready_value) => ready_value,
            Err(propagated_error) => return Err(From::from(propagated_error)),
        };

        let mut v = Vec::with_capacity(str_len + SIMDJSON_PADDING);
        unsafe {
            v.set_len(str_len + SIMDJSON_PADDING);
        };

        Ok(Deserializer {
            counts,
            structural_indexes,
            input,
            idx: 0,
            strings: v,
            str_offset: 0,
            iidx: 0,
        })
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn skip(&mut self) {
        self.idx += 1;
        self.iidx = unsafe { *self.structural_indexes.get_unchecked(self.idx) as usize };
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn c(&self) -> u8 {
        unsafe {
            *self
                .input
                .get_unchecked(*self.structural_indexes.get_unchecked(self.idx) as usize)
        }
    }

                                             
                      
    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn next_(&mut self) -> u8 {
        unsafe {
            self.idx += 1;
            self.iidx = *self.structural_indexes.get_unchecked(self.idx) as usize;
            *self.input.get_unchecked(self.iidx)
        }
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn count_elements(&self) -> usize {
        unsafe { *self.counts.get_unchecked(self.idx) }
    }

                                                                                    
                                   
    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn parse_short_str_(&mut self) -> Result<&'de str> {
        let idx = self.iidx + 1;
        let src: &[u8] = unsafe { &self.input.get_unchecked(idx..) };

                                               
        #[allow(clippy::cast_ptr_alignment)]
        let v: __m256i =
            unsafe { _mm256_loadu_si256(src.get_unchecked(..32).as_ptr() as *const __m256i) };
        let bs_bits: u32 = unsafe {
            static_cast_u32!(_mm256_movemask_epi8(_mm256_cmpeq_epi8(
                v,
                _mm256_set1_epi8(b'\\' as i8)
            )))
        };
        let quote_mask = unsafe { _mm256_cmpeq_epi8(v, _mm256_set1_epi8(b'"' as i8)) };
        let quote_bits = unsafe { static_cast_u32!(_mm256_movemask_epi8(quote_mask)) };
        if (bs_bits.wrapping_sub(1) & quote_bits) != 0 {
            let quote_dist: u32 = trailingzeroes(u64::from(quote_bits)) as u32;
            self.str_offset = idx + quote_dist as usize;
            unsafe {
                let v = self.input.get_unchecked(idx..idx + quote_dist as usize) as *const [u8]
                    as *const str;
                Ok(&*v)
            }
        } else {
            self.parse_str_()
        }
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn parse_str_(&mut self) -> Result<&'de str> {
        use std::slice::from_raw_parts_mut;
                                      
        let idx = self.iidx + 1;
                                  

        let needs_relocation = idx - self.str_offset <= 32;
                                                              
                                                                                      
                                                     

                                                                         
                                                                      
                             
                                                                      
                                                               
        let dst: &mut [u8] = if needs_relocation {
            &mut self.strings
        } else {
            let ptr = self.input.as_mut_ptr();
            unsafe {
                from_raw_parts_mut(ptr.add(self.str_offset), self.input.len() - self.str_offset)
            }
        };
        let src: &[u8] = unsafe { &self.input.get_unchecked(idx..) };
        let mut src_i: usize = 0;
        let mut dst_i: usize = 0;
        loop {
            #[allow(clippy::cast_ptr_alignment)]
            let v: __m256i =
                unsafe { _mm256_loadu_si256(src.as_ptr().add(src_i) as *const __m256i) };

            #[allow(clippy::cast_ptr_alignment)]
            unsafe {
                _mm256_storeu_si256(dst.as_mut_ptr().add(dst_i) as *mut __m256i, v)
            };

                                                                                      
                    
            let bs_bits: u32 = unsafe {
                static_cast_u32!(_mm256_movemask_epi8(_mm256_cmpeq_epi8(
                    v,
                    _mm256_set1_epi8(b'\\' as i8)
                )))
            };
            let quote_mask = unsafe { _mm256_cmpeq_epi8(v, _mm256_set1_epi8(b'"' as i8)) };
            let quote_bits = unsafe { static_cast_u32!(_mm256_movemask_epi8(quote_mask)) };
            if (bs_bits.wrapping_sub(1) & quote_bits) != 0 {
                                                                                    
                                                 
                let quote_dist: u32 = trailingzeroes(u64::from(quote_bits)) as u32;

                                       
                                                                                        
                                                                                       
                                                                                             
                                        

                                                                                                

                dst_i += quote_dist as usize;
                unsafe {
                    if needs_relocation {
                        self.input
                            .get_unchecked_mut(self.str_offset..self.str_offset + dst_i as usize)
                            .clone_from_slice(&self.strings.get_unchecked(..dst_i));
                    }
                    let v = self
                        .input
                        .get_unchecked(self.str_offset..self.str_offset + dst_i as usize)
                        as *const [u8] as *const str;
                    self.str_offset += dst_i as usize;
                    return Ok(&*v);
                }

                                                                                       
                                                 
            }
            if (quote_bits.wrapping_sub(1) & bs_bits) != 0 {
                                                  
                let bs_dist: u32 = trailingzeroes(u64::from(bs_bits));
                let escape_char: u8 = unsafe { *src.get_unchecked(src_i + bs_dist as usize + 1) };
                                                                   
                if escape_char == b'u' {
                                                                                  
                                                                  
                    src_i += bs_dist as usize;
                    dst_i += bs_dist as usize;
                    let (o, s) = if let Ok(r) =
                        handle_unicode_codepoint(unsafe { src.get_unchecked(src_i..) }, unsafe {
                            dst.get_unchecked_mut(dst_i..)
                        }) {
                        r
                    } else {
                        return Err(self.error(ErrorType::InvlaidUnicodeCodepoint));
                    };
                    if o == 0 {
                        return Err(self.error(ErrorType::InvlaidUnicodeCodepoint));
                    };
                                                                                     
                    src_i += s;
                    dst_i += o;
                } else {
                                                                                        
                                                           
                                                                                       
                                               
                    let escape_result: u8 =
                        unsafe { *ESCAPE_MAP.get_unchecked(escape_char as usize) };
                    if escape_result == 0 {
                        return Err(self.error(ErrorType::InvalidEscape));
                    }
                    unsafe {
                        *dst.get_unchecked_mut(dst_i + bs_dist as usize) = escape_result;
                    }
                    src_i += bs_dist as usize + 2;
                    dst_i += bs_dist as usize + 1;
                }
            } else {
                                                                                        
                           
                src_i += 32;
                dst_i += 32;
            }
        }
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn parse_number_root(&mut self, minus: bool) -> Result<Number> {
        let input = unsafe { &self.input.get_unchecked(self.iidx..) };
        let len = input.len();
        let mut copy = vec![0u8; len + SIMDJSON_PADDING];
        copy[len] = 0;
        unsafe {
            copy.as_mut_ptr().copy_from(input.as_ptr(), len);
        };
        self.parse_number_int(&copy, minus)
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn parse_number(&mut self, minus: bool) -> Result<Number> {
        let input = unsafe { &self.input.get_unchecked(self.iidx..) };
        let len = input.len();
        if len < SIMDJSON_PADDING {
            let mut copy = vec![0u8; len + SIMDJSON_PADDING];
            unsafe {
                copy.as_mut_ptr().copy_from(input.as_ptr(), len);
            };
            self.parse_number_int(&copy, minus)
        } else {
            self.parse_number_int(input, minus)
        }
    }

    #[cfg_attr(not(feature = "no-inline"), inline(always))]
    fn parse_number_(&mut self, minus: bool) -> Result<Number> {
        let input = unsafe { &self.input.get_unchecked(self.iidx..) };
        self.parse_number_int(input, minus)
    }
}

            
           
                                 
                
                                                                                                   
      
                           
                             
                           
                   

           
                 
                                       
                                                
                                                               
                                      
     

           
                 
                                        
                                                
                                                               
                                      
     

           
                 
                                          
                                                
                                                               
                                      
     

           
                 
                                                       
                                                
                                                               
                                      
                                      
     

           
                 
                                                   
                                                
                                                               
                                      
                                      
     

           
                
                                     
                                                
                                                 
                                                         
                                 
                                  
     

           
                    
                                         
                               
                                                  
                                                

                                                                              
                                                                      
                                    
                                                             
     

           
                     
                                          
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                              
                        
     

           
                
                                         
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                       
     

           
              
                                       
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                           
     

           
               
                                      
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                          
     

           
              
                                      
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                          
     

           
                    
                                       
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                           
     

           
                
                                         
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                                                             
     

           
                 
                                              
                               
                                                  
                                                
                                                                              
                                                                      
                                                               
                                    
     

           
                       
                                         
                                                
                                                                              
                                                                      
                        
                         
     

           
                        
                                           
                                                
                                                                              
                                                                      
                        
                         
     
           
                        
                                              
                                                
                                                                              
                                                                      
                        
                         
     

           
                        
                                              
                                                
                                                                              
                                                                      
                        
                         
     

           
                       
                                          
                               
                                                  
                                                
                                                                              
                                                                      
                                                           
                                    
     

           
                      
                                          
                               
                                                  
                                                
                                                                                         
                                                                                
                                                                
                                    
     

           
                          
                                          
                               
                               
                                                
                                                  
                                                  
                                                                              
                                               
                                                   
                                                                       
                                    
                                    
                                 
                                  
     

           
                       
                                            
                               
                                                  
                                                
                                                                                         
                                                                                
                   
                              
                                                        
          
                                    
     

           
                          
                                                      
                               
                                                  
                                                
                                                                                         
                                                                                
                   
                              
                                 
                                     
                            
                            
               
          
                                    
     

           
                            
                                                
                               
                                                  
                                                
                   
                              
                                                       
          
                                                                              
                                                                      
                                    
     

           
                            
                                                          
                               
                                                  
                                                
                   
                              
                                 
                                    
                                     
               
          
                                                                              
                                                                      
                                    
     

           
               
                                                                 
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                   
                              
                                 
                                
                                  
                                          
               
          
     

           
                       
                                                                          
                               
                                                  
                                                
                   
                              
                                 
                                
                                                                           
                                   
                                  
               
          

                                                                              
                                                                      
                                    
     

           
                       
                                                                            
                                                
                                                                              
                                                                      
                                   
     

           
               
                                                
                                                
                                                                      
                                    
                                         
                                       
                                     
     

           
                  
                                              
                                                
                                                                              
                                                                      
                                    
     

           
                    
                                              
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                   
                              
                                                                          
          
     

           
               
                                                         
                                                
                                                                              
                                                                      
                                   
     

           
               
                                            
                               
                                                  
                                                
                                                       
                                                                              
                                                                      
                                    
     
           
                    
                                                    
                               
                                                  
                                                
                   
                              
                                                             
          
                                                                              
                                                                      
                                    
     

           
                      
                                                      
                               
                                                  
                                                
                   
                              
                                                   
                            
                            
                 
          

                                                                              
                                                                      
                                    
     

           
                            
                                                        
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                   
                              
                                                                     
                            
                            
                   
          
     

           
                     
                                                        
                                                
                                                                              
                                                                      
                                   
     

           
                     
                                                                
                                                
                                                                              
                                                                      
                                   
     

           
                     
                                                              
                                                
                                                                              
                                                                      
                                   
     

           
                 
                                                           
                                                
                                                                                        
                                                                               
                                   
     

                                                              
             
           
                 
                                                            
                                                
                                                                                        
                                                                               
                                   
     

           
               
                                                          
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                               
                                                       
                                                            
     

           
               
                                                                            
                               
                                                  
                                                
                                                                              
                                                                      
                                    
                               
                                                       
                                                       
                                                            
     

           
               
                                                                              
                                                
                                                                                 
                                                                        
                                   
     

           
               
                                                                                
                                                
                                                                                      
                                                                             
                                   
     

           
               
                                 
                                                                                                   
          
                                                
                                                                                      
                                                                             
                                   
     
           
               
                                                                                 
                                                
                                                                                           
                                                                                  
                                   
     
           
               
                                                                                                                           
                                                
                                                                                           
                                                                                  
                                   
     

           
               
                                                                                                                             
                                                
                                                                                                
                                                                                       
                                   
     

           
               
                                                                                                                             
                                                
                                                                                              
                                                                                     
                                   
     

                                            
                
               
               
     

                                            
                 
               
     

           
              
                                                       
                                                
                                                                          
                                                                 
                                   
     

           
               
                   
                                                                                                   
                                                
                                                                                           
                                                                                  
                                   
     

           
               
                                 
                                                                                            
          
                                                
                                                            
                                                           
                                                                                                   
                                   
     

           
               
                                                                     
                                                
                                                                                            
                                                                                   
                                   
     

           
                 
                                                                                                                                                                                                                 
                                                
                                                                                           
                                                                                  
                                   
     

           
                       
                                    
                                                                    
                                    
                                                
                                                                                        
                                                                               
                                   
     

           
                
                                                
                                                               
                                
                                                    
                                                                     
                                                     
                                               
         
                          
                                                
                                                               
                          
                                
                       
                                     
                             
                                       
                                 
                             
                                   
         

                                 
               
 
                  
                                               
                                          
                                                  
                                                    
                                                  
                                                
                                              
                                            
                                           
                                         
                                            
                                         
                                       
                                         
                                        
                                      
                                             
      
                                 
                              
      
                     
             
                  
                          
                      
                   
                                      
                      
                  
                 
        
                          
                       
                   
                  
                 
       
      
                  
                          
                      
                                                 
                                        
                      
                  
                  
                 
        
                          
                       
                   
                  
                  
                 
       
     
   
 
   
          
                                                
                                                                                  
                                                                         
                                   
     

                                                                     
                                                                
                                            
           
                       
                                                    
                              
                 
                                              
                                                                                         
                              
     

           
             
                       
                                                    
                              
                 
                                              
                                                                                         
                              
     

                           
                                            
                               
                              
                                                
                                                                                                                         
                                                
                                       
          
                            
                                 
                                                       
                                                        
                     
                            
                                                                                
                                                                                       
                                                                                          
                 
              
         
                                                                       
                
     

                                                 
                               
                              
                                                
                                                                                  
                                                
                                       
          
                            
                                 
                                                       
                                                        
                     
                            
                                                                                
                                                                                       
                                                                                          
                 
              
         
                
     

               
                                           
                                                                               
                                                    
                       
                                        
           

               
                                                             
                                                  
                                            
                                                                        
                                                            
                                 
         

     
               
                                           
                                                                               
                                                    
                       
                                        
           

               
                                       
                                                                                             
                                       
                                                    
                                                                                
                                                  
                                                      
                                                    
                                       
                                                    
                                                  
                                                      
                                              
                                                            
                                       
                                                 
                                                                                                     
             

         

     

                                             
                                                                 
     
               
                                           
                                                                               
                                                    
                       
                                        
           
               
                                       
                                   
                                   
                                   

                                                             
                                               
                                            

         
     

               
                                           
                                                                               
                                                    
                       
                                        
           

               
                                      
                                   
                                                    
                                   
                                                    
                                   
                                                    
                                                             
                                               
                                            

         
     
 
