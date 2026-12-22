use super::Bits64;
use crate::definitions::Image;
use image::{Luma, imageops};

/// Stores the result of [`average_hash`].
/// Implements [`Hash`] trait.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct AverageHash(Bits64);

impl AverageHash {
    /// Compute the [hamming distance] between hashes.
    ///
                                                                          
    pub fn hamming_distance(self, AverageHash(other): AverageHash) -> u32 {
        self.0.hamming_distance(other)
    }
}

/// Compute the [average hash] of a grayscale image.
pub fn average_hash(img: &Image<Luma<f32>>) -> AverageHash {
    const HASH_SIZE: u32 = 8;
    let resized = imageops::resize(img, HASH_SIZE, HASH_SIZE, imageops::FilterType::Lanczos3);
    let num_pixels = (HASH_SIZE * HASH_SIZE) as usize;
    debug_assert_eq!(num_pixels, resized.len() as usize);

    let sum: f32 = resized.pixels().map(|p| p[0]).sum();
    let mean = sum / num_pixels as f32;
    let bits = resized.pixels().map(|p| p[0] > mean);
    AverageHash(Bits64::new(bits))
}

            
           
                 

           
                                               
                                        
                       
                       
                      
          
                                      
                                                   
     

           
                                              
                                         
                       
                       
                        
          
                                    
                                               

                                        
                                        

                                                                                 
                                                   
     
 
