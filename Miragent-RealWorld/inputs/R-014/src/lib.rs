//! lzf is a very small data compression library.
//!
                                                                              
//! by Marc Lehmann in portable C.
//!
//! This Rust library is a rewrite of the original C code
//! and fully compatible with compressed data from the C code (and vice versa).
//!
//! # Basic Operation
//!
                  
              
                        
   
                                                             
   
                                                                         
       

use std::fmt;

mod compress;
mod decompress;
pub use compress::compress;
pub use decompress::decompress;

#[derive(PartialEq, Eq, Clone, Debug, Copy)]
pub enum LzfError {
    BufferTooSmall,
    DataCorrupted,
    NoCompressionPossible,
    UnknownError(i32)
}

impl fmt::Display for LzfError {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        match *self {
            LzfError::BufferTooSmall => {
                write!(f, "the given buffer is too small to handle the uncompressed data")
            }
            LzfError::DataCorrupted => {
                write!(f, "the given data is corrupted")
            }
            LzfError::NoCompressionPossible => {
                write!(f, "the input data cannot be compressed")
            }
            LzfError::UnknownError(err) => {
                write!(f, "unknown error, code {}", err)
            }
        }
    }
}

pub type LzfResult<T> = Result<T, LzfError>;

       
                                
                                      
                                                                                 
                                                                    
     
 

       
                          
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      

                                      
                           
                                             
         
                                                                     
     
 

       
                                           
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      

                                                       
                   
                                                                     
      

                                                
                             
                                                        
                                                            
          
                                                                       
      
 
