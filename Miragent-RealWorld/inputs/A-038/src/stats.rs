//! Statistical properties of images.

use crate::definitions::Image;
use image::{GenericImageView, GrayImage, Pixel, Primitive};
use num::Bounded;

/// A minimum and maximum value returned by [`min_max()`]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct MinMax<T> {
    /// The minimum value
    pub min: T,
    /// The maximum value
    pub max: T,
}

/// Returns the minimum and maximum values per channel in an image.
///
/// # Panics
///
/// 1. If `image.is_empty()`
///
/// # Examples
///
       
                         
                  
                             
                 
                                  
   
                            
                
                 
   
                                              
                                     
   
                               
                               
       
        
pub fn min_max<P, T>(image: &Image<P>) -> Vec<MinMax<T>>
where
    P: Pixel<Subpixel = T>,
    T: Ord + Copy,
{
    assert!(
        !image.is_empty(),
        "cannot find the min_max() of an empty image"
    );

    let mut ranges = vec![(None, None); P::CHANNEL_COUNT as usize];

    for pix in image.pixels() {
        for (i, c) in pix.channels().iter().enumerate() {
            let (current_min, current_max) = &mut ranges[i];

            if current_min.is_none_or(|x| c < x) {
                *current_min = Some(c);
            }
            if current_max.is_none_or(|x| c > x) {
                *current_max = Some(c);
            }
        }
    }

    ranges
        .into_iter()
        .map(|(min, max)| MinMax {
            min: *min.unwrap(),
            max: *max.unwrap(),
        })
        .collect()
}

/// A set of per-channel histograms from an image with 8 bits per channel.
pub struct ChannelHistogram {
    /// Per-channel histograms.
    pub channels: Vec<[u32; 256]>,
}

/// Returns a vector of per-channel histograms.
pub fn histogram<P>(image: &Image<P>) -> ChannelHistogram
where
    P: Pixel<Subpixel = u8>,
{
    let mut hist = vec![[0u32; 256]; P::CHANNEL_COUNT as usize];

    for pix in image.pixels() {
        for (i, c) in pix.channels().iter().enumerate() {
            hist[i][*c as usize] += 1;
        }
    }

    ChannelHistogram { channels: hist }
}

/// A set of per-channel cumulative histograms from an image with 8 bits per channel.
pub struct CumulativeChannelHistogram {
    /// Per-channel cumulative histograms.
    pub channels: Vec<[u32; 256]>,
}

/// Returns per-channel cumulative histograms.
pub fn cumulative_histogram<P>(image: &Image<P>) -> CumulativeChannelHistogram
where
    P: Pixel<Subpixel = u8>,
{
    let mut hist = histogram(image);

    for c in 0..hist.channels.len() {
        for i in 1..hist.channels[c].len() {
            hist.channels[c][i] += hist.channels[c][i - 1];
        }
    }

    CumulativeChannelHistogram {
        channels: hist.channels,
    }
}

/// Returns the `p`th percentile of the pixel intensities in an image.
///
/// We define the `p`th percentile intensity to be the least `x` such
/// that at least `p`% of image pixels have intensity less than or
/// equal to `x`.
///
/// # Panics
/// If `p > 100`.
///
/// # Examples
       
                         
                  
                             
                 
                                     
   
                            
                      
                        
   
                                     
                                         
   
                                                 
                                          
   
                                                                                
                                          
   
                                       
                                            
       
       
pub fn percentile(image: &GrayImage, p: u8) -> u8 {
    assert!(p <= 100, "requested percentile must be <= 100");

    let cum_hist = cumulative_histogram(image).channels[0];
    let total = cum_hist[255] as u64;

    for i in 0..256 {
        if 100 * cum_hist[i] as u64 / total >= p as u64 {
            return i as u8;
        }
    }

    unreachable!();
}

/// Returns the square root of the mean of the squares of differences
/// between all subpixels in left and right. All channels are considered
/// equally. If you do not want this (e.g. if using RGBA) then change
/// image formats first.
pub fn root_mean_squared_error<I, J, P>(left: &I, right: &J) -> f64
where
    I: GenericImageView<Pixel = P>,
    J: GenericImageView<Pixel = P>,
    P: Pixel,
    P::Subpixel: Into<f64>,
{
    mean_squared_error(left, right).sqrt()
}

/// Returns the peak signal to noise ratio for a clean image and its noisy
/// approximation. All channels are considered equally. If you do not want this
/// (e.g. if using RGBA) then change image formats first.
                                                                                                                
pub fn peak_signal_to_noise_ratio<I, J, P>(original: &I, noisy: &J) -> f64
where
    I: GenericImageView<Pixel = P>,
    J: GenericImageView<Pixel = P>,
    P: Pixel,
    P::Subpixel: Into<f64> + Primitive,
{
    let max: f64 = <P::Subpixel as Bounded>::max_value().into();
    let mse = mean_squared_error(original, noisy);
    20f64 * max.log(10f64) - 10f64 * mse.log(10f64)
}

fn mean_squared_error<I, J, P>(left: &I, right: &J) -> f64
where
    I: GenericImageView<Pixel = P>,
    J: GenericImageView<Pixel = P>,
    P: Pixel,
    P::Subpixel: Into<f64>,
{
    assert_dimensions_match!(left, right);
    let mut sum_squared_diffs = 0f64;
    for (p, q) in left.pixels().zip(right.pixels()) {
        for (c, d) in p.2.channels().iter().zip(q.2.channels().iter()) {
            let fc: f64 = (*c).into();
            let fd: f64 = (*d).into();
            let diff = fc - fd;
            sum_squared_diffs += diff * diff;
        }
    }
    let count = (left.width() * left.height() * P::CHANNEL_COUNT as u32) as f64;
    sum_squared_diffs / count
}

            
           
                 

           
                     
                               
                             
                             
                               
                             
                            
          

                   
                            
                 
                                          
                                            
                                           
             
         
     

           
                                    
                                                         
                                                            

                                             
                                                      
     

           
                                        
                               
                             
                             
                             
                             
                            
          

                                                
                                 
                                 
                                 

                                          
                                                   

                                      
                                       
                                       
                             
                                                    

                                          
                                                   
     

           
                         
                                                         
                                                 

                                             
     

           
                             
                               
                             
                             
                             
                             
                            
          

                                     
                                 
                                 
                                 

                                          
                                                   

                                      
                             
                                      
                             
                                      
                             
                                                    

                                          
                                                   
     

           
                                                 
                               
                    
                     

                                
                    
                     

                                                         
                                              
                                  
     

           
                                           
                                                    
                                                     
                                                         
                                              
                                  
     

           
                   
                                                               
                                     
                                      
                                                       
     
 

                 
            
             
                 
                                                
                      

                                                            
                                                                                       
     

                                                             
                                                                                       
     

            
                                                           
                                          
                                            

                   
                                                               
                                   
           
     

                                                              
                                                                 
     

                                                               
                                                                 
     

            
                                                            
                                           
                                             

                   
                                                               
                                   
           
     
 
