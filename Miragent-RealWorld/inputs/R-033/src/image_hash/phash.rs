use super::{Bits64, signals};
use crate::definitions::Image;
use image::{Luma, imageops, math::Rect};
use std::borrow::Cow;

/// Stores the result of the [`phash`].
/// Implements [`Hash`] trait.
///
/// # Note
/// The hash value may vary between versions.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct PHash(Bits64);

impl PHash {
    /// Compute the [hamming distance] between hashes.
    ///
    /// # Example
                 
                                  
       
                     
                                                                    
                                                                     
                                             
                                             
                                            
           
           
    ///
                                                                          
    pub fn hamming_distance(self, PHash(other): PHash) -> u32 {
        self.0.hamming_distance(other)
    }
}

/// Compute the [pHash] using [DCT].
///
/// # Example
///
             
                              
   
                 
                                                              
                                                               
                                         
                                         
                                        
       
       
///
                                                          
                                                                  
pub fn phash(img: &Image<Luma<f32>>) -> PHash {
    const N: u32 = 8;
    const HASH_FACTOR: u32 = 4;
    let img = imageops::resize(
        img,
        HASH_FACTOR * N,
        HASH_FACTOR * N,
        imageops::FilterType::Lanczos3,
    );
    let dct = signals::dct2d(Cow::Owned(img));
    let topleft = Rect {
        x: 1,
        y: 1,
        width: N,
        height: N,
    };
    let topleft_dct = crate::compose::crop(&dct, topleft);
    debug_assert_eq!(topleft_dct.dimensions(), (N, N));
    assert_eq!(topleft_dct.len(), (N * N) as usize);
    let mean =
        topleft_dct.iter().copied().reduce(|a, b| a + b).unwrap() / (topleft_dct.len() as f32);
    let bits = topleft_dct.iter().map(|&x| x > mean);
    PHash(Bits64::new(bits))
}

            
           
                 
           
                     
                                         
                       
                      
          
                                    
                                                 
                                    
                                                 

                                 
                                 
                                 

                                                     
                                                     
                                                     

                                                                                 

                                                   
                                                   
                                                   

                                                                               
     
 

                 
            
               
                 
                                               
                             

                         

               
               
                                                               
                                   
                                                       
         
     
 

                 
            
             
                 
                                          
                                   

                       

            
                                     
                                            
                   
                                      
                                  
           
     
 
