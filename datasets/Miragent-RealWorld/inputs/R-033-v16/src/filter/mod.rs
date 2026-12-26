//! Functions for filtering images.

pub mod bilateral;
mod median;
pub use self::bilateral::bilateral_filter;
pub use self::median::median_filter;

mod sharpen;
pub use self::sharpen::*;

mod box_filter;
pub use self::box_filter::box_filter;

use image::{GenericImageView, GrayImage, Luma, Pixel, Primitive};

use crate::definitions::{Clamp, Image};
use crate::kernel::{self, Kernel};
use crate::map::{ChannelMap, WithChannel};
use num::Num;

use std::cmp::{max, min};
use std::f32;

/// Returns 2d correlation of an image. Intermediate calculations are performed
/// at type K, and the results converted to pixel Q via f. Pads by continuity.
///
/// # Panics
/// If `P::CHANNEL_COUNT != Q::CHANNEL_COUNT`
pub fn filter<P, K, F, Q>(image: &Image<P>, kernel: Kernel<K>, mut f: F) -> Image<Q>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K>,
    Q: Pixel,
    F: FnMut(K) -> Q::Subpixel,
    K: Copy + Num,
{
    assert_eq!(P::CHANNEL_COUNT, Q::CHANNEL_COUNT);
    let num_channels = P::CHANNEL_COUNT as usize;
    let zero = K::zero();

    let (width, height) = image.dimensions();
    let mut out = Image::<Q>::new(width, height);
    let mut acc = vec![zero; num_channels];
    let (k_width, k_height) = (kernel.width as i64, kernel.height as i64);
    let (width, height) = (width as i64, height as i64);

    for y in 0..height {
        for x in 0..width {
            for k_y in 0..k_height {
                let y_p = min(height - 1, max(0, y + k_y - k_height / 2)) as u32;
                for k_x in 0..k_width {
                    let x_p = min(width - 1, max(0, x + k_x - k_width / 2)) as u32;

                    debug_assert!(image.in_bounds(x_p, y_p));
                    let pixel = unsafe { image.unsafe_get_pixel(x_p, y_p) };
                    accumulate(&mut acc, &pixel, unsafe {
                        kernel.get_unchecked(k_x as u32, k_y as u32)
                    });
                }
            }
            let out_channels = out.get_pixel_mut(x as u32, y as u32).channels_mut();
            for (a, c) in acc.iter_mut().zip(out_channels) {
                *c = f(*a);
                *a = zero;
            }
        }
    }
    out
}

#[cfg(feature = "rayon")]
                                                 
pub fn filter_parallel<P, K, F, Q>(image: &Image<P>, kernel: Kernel<K>, f: F) -> Image<Q>
where
    P: Pixel + Sync,
    P::Subpixel: Into<K> + Sync,
    Q: Pixel + Send,
    F: Sync + Fn(K) -> Q::Subpixel,
    K: Copy + Num + Sync,
{
    use num::Zero;
    use rayon::prelude::*;

    assert_eq!(P::CHANNEL_COUNT, Q::CHANNEL_COUNT);
    let num_channels = P::CHANNEL_COUNT as usize;

    let (k_width, k_height) = (kernel.width as i64, kernel.height as i64);
    let (width, height) = (image.width() as i64, image.height() as i64);

    let out_rows: Vec<Vec<_>> = (0..height)
        .into_par_iter()
        .map(|y| {
            let mut out_row = Vec::with_capacity(image.width() as usize);
            let mut out_pixel = vec![Q::Subpixel::zero(); num_channels];
            let mut acc = vec![K::zero(); num_channels];

            for x in 0..width {
                for k_y in 0..k_height {
                    let y_p = min(height - 1, max(0, y + k_y - k_height / 2)) as u32;
                    for k_x in 0..k_width {
                        let x_p = min(width - 1, max(0, x + k_x - k_width / 2)) as u32;

                        debug_assert!(image.in_bounds(x_p, y_p));
                        let pixel = unsafe { image.unsafe_get_pixel(x_p, y_p) };
                        accumulate(&mut acc, &pixel, unsafe {
                            kernel.get_unchecked(k_x as u32, k_y as u32)
                        });
                    }
                }
                for (a, c) in acc.iter_mut().zip(out_pixel.iter_mut()) {
                    *c = f(*a);
                    *a = K::zero();
                }
                out_row.push(*Q::from_slice(&out_pixel));
            }
            out_row
        })
        .collect();

    Image::from_fn(image.width(), image.height(), |x, y| {
        out_rows[y as usize][x as usize]
    })
}

#[inline]
fn gaussian_pdf(x: f32, sigma: f32) -> f32 {
                                                                              
    (sigma * (2.0 * f32::consts::PI).sqrt()).recip() * (-x.powi(2) / (2.0 * sigma.powi(2))).exp()
}

/// Construct a one dimensional float-valued kernel for performing a Gaussian blur
/// with standard deviation sigma.
fn gaussian_kernel_f32(sigma: f32) -> Vec<f32> {
    let kernel_radius = (2.0 * sigma).ceil() as usize;
    let mut kernel_data = vec![0.0; 2 * kernel_radius + 1];
    for i in 0..kernel_radius + 1 {
        let value = gaussian_pdf(i as f32, sigma);
        kernel_data[kernel_radius + i] = value;
        kernel_data[kernel_radius - i] = value;
    }
    let sum: f32 = kernel_data.iter().sum();
    kernel_data.iter_mut().for_each(|x| *x /= sum);

    kernel_data
}

/// Blurs an image using a Gaussian of standard deviation sigma.
/// The kernel used has type f32 and all intermediate calculations are performed
/// at this type.
///
/// # Panics
///
/// Panics if `sigma <= 0.0`.
// TODO: Integer type kernel, approximations via repeated box filter.
#[must_use = "the function does not modify the original image"]
pub fn gaussian_blur_f32<P>(image: &Image<P>, sigma: f32) -> Image<P>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<f32> + Clamp<f32>,
{
    assert!(sigma > 0.0, "sigma must be > 0.0");
    let kernel = gaussian_kernel_f32(sigma);
    separable_filter_equal(image, &kernel)
}

/// Returns 2d correlation of view with the outer product of the 1d
/// kernels `h_kernel` and `v_kernel`.
#[must_use = "the function does not modify the original image"]
pub fn separable_filter<P, K>(image: &Image<P>, h_kernel: &[K], v_kernel: &[K]) -> Image<P>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K> + Clamp<K>,
    K: Num + Copy,
{
    assert_eq!(
        h_kernel.len(),
        v_kernel.len(),
        "the two 1D kernels must be the same length"
    );

    let h = horizontal_filter(image, h_kernel);
    vertical_filter(&h, v_kernel)
}

/// Returns 2d correlation of an image with the outer product of the 1d
/// kernel filter with itself.
#[must_use = "the function does not modify the original image"]
pub fn separable_filter_equal<P, K>(image: &Image<P>, kernel: &[K]) -> Image<P>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K> + Clamp<K>,
    K: Num + Copy,
{
    separable_filter(image, kernel, kernel)
}

/// Returns 2d correlation of an image with a row-major kernel. Intermediate calculations are
/// performed at type K, and the results clamped to subpixel type S. Pads by continuity.
///
/// A parallelized version of this function exists with [`filter_clamped_parallel`] when
/// the crate `rayon` feature is enabled.
pub fn filter_clamped<P, K, S>(image: &Image<P>, kernel: Kernel<K>) -> Image<ChannelMap<P, S>>
where
    P: WithChannel<S>,
    P::Subpixel: Into<K>,
    K: Num + Copy + From<<P as image::Pixel>::Subpixel>,
    S: Clamp<K> + Primitive,
{
    filter(image, kernel, S::clamp)
}

#[cfg(feature = "rayon")]
                                                         
pub fn filter_clamped_parallel<P, K, S>(
    image: &Image<P>,
    kernel: Kernel<K>,
) -> Image<ChannelMap<P, S>>
where
    P: Sync + WithChannel<S>,
    P::Subpixel: Into<K> + Sync,
    <P as WithChannel<S>>::Pixel: Send,
    K: Num + Copy + From<<P as image::Pixel>::Subpixel> + Sync,
    S: Clamp<K> + Primitive + Send,
{
    filter_parallel(image, kernel, S::clamp)
}

/// Returns horizontal correlations between an image and a 1d kernel.
/// Pads by continuity. Intermediate calculations are performed at
/// type K.
#[must_use = "the function does not modify the original image"]
pub fn horizontal_filter<P, K>(image: &Image<P>, kernel: &[K]) -> Image<P>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K> + Clamp<K>,
    K: Num + Copy,
{
    // Don't replace this with a call to filter() without
    // checking the benchmark results. At the time of writing this
    // specialised implementation is faster.
    let (width, height) = image.dimensions();
    let mut out = Image::<P>::new(width, height);
    let zero = K::zero();
    let mut acc = vec![zero; P::CHANNEL_COUNT as usize];
    let k_width = kernel.len() as i32;
    let half_k = k_width / 2;

    // Typically the image side will be much larger than the kernel length.
    // In that case we can remove a lot of bounds checks for most pixels.
    if k_width >= width as i32 {
        for y in 0..height {
            for x in 0..width {
                for (i, k) in kernel.iter().enumerate() {
                    let x_unchecked = (x as i32) + i as i32 - half_k;
                    let x_p = max(0, min(x_unchecked, width as i32 - 1)) as u32;
                    debug_assert!(image.in_bounds(x_p, y));
                    let p = unsafe { image.unsafe_get_pixel(x_p, y) };
                    accumulate(&mut acc, &p, *k);
                }

                let out_channels = out.get_pixel_mut(x, y).channels_mut();
                clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
            }
        }

        return out;
    }

    for y in 0..height {
        // Left margin - need to check lower bound only
        for x in 0..half_k {
            for (i, k) in kernel.iter().enumerate() {
                let x_unchecked = x + i as i32 - half_k;
                let x_p = max(0, x_unchecked) as u32;
                debug_assert!(image.in_bounds(x_p, y));
                let p = unsafe { image.unsafe_get_pixel(x_p, y) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x as u32, y).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }

        // Neither margin - don't need bounds check on either side
        for x in half_k..(width as i32 - half_k) {
            for (i, k) in kernel.iter().enumerate() {
                let x_unchecked = x + i as i32 - half_k;
                let x_p = x_unchecked as u32;
                debug_assert!(image.in_bounds(x_p, y));
                let p = unsafe { image.unsafe_get_pixel(x_p, y) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x as u32, y).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }

        // Right margin - need to check upper bound only
        for x in (width as i32 - half_k)..(width as i32) {
            for (i, k) in kernel.iter().enumerate() {
                let x_unchecked = x + i as i32 - half_k;
                let x_p = min(x_unchecked, width as i32 - 1) as u32;
                debug_assert!(image.in_bounds(x_p, y));
                let p = unsafe { image.unsafe_get_pixel(x_p, y) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x as u32, y).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }
    }

    out
}

/// Returns horizontal correlations between an image and a 1d kernel.
/// Pads by continuity.
#[must_use = "the function does not modify the original image"]
pub fn vertical_filter<P, K>(image: &Image<P>, kernel: &[K]) -> Image<P>
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K> + Clamp<K>,
    K: Num + Copy,
{
    // Don't replace this with a call to filter() without
    // checking the benchmark results. At the time of writing this
    // specialised implementation is faster.
    let (width, height) = image.dimensions();
    let mut out = Image::<P>::new(width, height);
    let zero = K::zero();
    let mut acc = vec![zero; P::CHANNEL_COUNT as usize];
    let k_height = kernel.len() as i32;
    let half_k = k_height / 2;

    // Typically the image side will be much larger than the kernel length.
    // In that case we can remove a lot of bounds checks for most pixels.
    if k_height >= height as i32 {
        for y in 0..height {
            for x in 0..width {
                for (i, k) in kernel.iter().enumerate() {
                    let y_unchecked = (y as i32) + i as i32 - half_k;
                    let y_p = max(0, min(y_unchecked, height as i32 - 1)) as u32;
                    debug_assert!(image.in_bounds(x, y_p));
                    let p = unsafe { image.unsafe_get_pixel(x, y_p) };
                    accumulate(&mut acc, &p, *k);
                }

                let out_channels = out.get_pixel_mut(x, y).channels_mut();
                clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
            }
        }

        return out;
    }

    // Top margin - need to check lower bound only
    for y in 0..half_k {
        for x in 0..width {
            for (i, k) in kernel.iter().enumerate() {
                let y_unchecked = y + i as i32 - half_k;
                let y_p = max(0, y_unchecked) as u32;
                debug_assert!(image.in_bounds(x, y_p));
                let p = unsafe { image.unsafe_get_pixel(x, y_p) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x, y as u32).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }
    }

    // Neither margin - don't need bounds check on either side
    for y in half_k..(height as i32 - half_k) {
        for x in 0..width {
            for (i, k) in kernel.iter().enumerate() {
                let y_unchecked = y + i as i32 - half_k;
                let y_p = y_unchecked as u32;
                debug_assert!(image.in_bounds(x, y_p));
                let p = unsafe { image.unsafe_get_pixel(x, y_p) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x, y as u32).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }
    }

    // Right margin - need to check upper bound only
    for y in (height as i32 - half_k)..(height as i32) {
        for x in 0..width {
            for (i, k) in kernel.iter().enumerate() {
                let y_unchecked = y + i as i32 - half_k;
                let y_p = min(y_unchecked, height as i32 - 1) as u32;
                debug_assert!(image.in_bounds(x, y_p));
                let p = unsafe { image.unsafe_get_pixel(x, y_p) };
                accumulate(&mut acc, &p, *k);
            }

            let out_channels = out.get_pixel_mut(x, y as u32).channels_mut();
            clamp_and_reset::<P, K>(&mut acc, out_channels, zero);
        }
    }

    out
}

fn accumulate<P, K>(acc: &mut [K], pixel: &P, weight: K)
where
    P: Pixel,
    P::Subpixel: Into<K>,
    K: Num + Copy,
{
    acc.iter_mut().zip(pixel.channels()).for_each(|(a, &c)| {
        *a = *a + c.into() * weight;
    });
}

fn clamp_and_reset<P, K>(acc: &mut [K], out_channels: &mut [P::Subpixel], zero: K)
where
    P: Pixel,
    <P as Pixel>::Subpixel: Into<K> + Clamp<K>,
    K: Num + Copy,
{
    for (accumulator, pixel_channel) in acc.iter_mut().zip(out_channels.iter_mut()) {
        let clamped_pixel = P::Subpixel::clamp(*accumulator);
        *pixel_channel = clamped_pixel;
        *accumulator = zero;
    }
}

/// Calculates the Laplacian of an image.
///
/// The Laplacian is computed by filtering the image using the following 3x3 kernel:
              
            
            
           
       
#[must_use = "the function does not modify the original image"]
pub fn laplacian_filter(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, kernel::LAPLACIAN_3X3)
}

#[must_use = "the function does not modify the original image"]
#[cfg(feature = "rayon")]
                                                           
pub fn laplacian_filter_parallel(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped_parallel(image, kernel::LAPLACIAN_3X3)
}

            
           
                 
                                           
                                       
                                 
                             
                        

           
                         
                                
                    
                    
                     

                        
                                      
                    
                     
                   
                 

                                              
                                                                      
                                                       
     

           
                                
                                
                    
                    
                     

                                                  
                                   
                    
                    
                     

                                      
                                                               

                                              
     

           
                                               
                                
                    
                    
                     

                                   
                       
                       
                        

                               
                                                               

                                              
     

                                                                       
                                                      
                                                                                    
                                                 
                                                    

                            
                               
                                   

                                                         
                                                                                          
                                                      
                                                                     

                                                       
                                                                 
                                   

                                                 
                 

                                                             
                                                     
             
         

           
     

                                                                     
                                                      
                                                                                  
                                                 
                                                    

                            
                               
                                   

                                                         
                                                                                          
                                                      
                                                                      

                                                       
                                                                 
                                   

                                                 
                 

                                                             
                                                     
             
         

           
     

                                                        
                                                                         
                                              
                   
                             
                                                                                  
                                                                                    
                                                                                      
                                            
                                    
                                       
                                                    
                                                                        
                                                  
                                                                                      

                                                                            
                                                                      

                                                                
                         
                     
                 
             
          
     

                                           
                                                                
                          
                                   
      

                                           
                                                              
                        
                                 
      

           
                                 
                                
                    
                    
                     

                                   
                    
                    
                     

                                      
                                                          

                                              
     

           
                                                                             
                                
                    
                    
                     

                                        
                                                      
     
           
                               
                                
                    
                    
                     

                                   
                    
                    
                     

                                      
                                                        

                                              
     

           
                                                                            
                                
                    
                    
                     

                                        
                                                    
     
           
                                                                       
                        
                                                
                     
                     
                    
                 

                                
                    
                    
                     

                                             
                       
                       
                      
          

                                                      
                                              
     

           
                             
                                                                                
                        
                                                    
                     
                     
                    
                 

                                
                    
                    
                     

                                             
                       
                       
                      
          

                                                               
                                              
     

           
                   
                                       
                           
                                     
     

           
                                                   
                                
                 
                  

                            
                                          
                                                     

                                   
                   
                    

                                              
     

           
                                              
                                  

                       
                                          
                                                     

                                     
                                              
     

           
                                                                      
                                
                 
                  

                        
                          
                          
                          
                         
          
                                          
                                                                                          

                                   
                   
                    

                                              
     
           
                   
                                                    
                                
                    
                    
                   
          
                                               
     

           
                   
                                                        
                                
                    
                    
                   
          
                                                
     

                                              
           
                                               
                                                                       
                                                     
                                                   
     

           
                                                
                                                                        
                                                     
                                                      
     
 

                 
            
               
                 
                                               
                             

               
               
                                      
                                                             
                                                                         
           
                                                     
                                                           
         

               
                                    
                                                              
                                                              
           
                                                                      
                                                                  
                 
               
                                                           
         

               
                                               
                                                              
                                                                  
           
                                                    
                                                           
         

               
                                             
                                                              
                                                                  
           
                                                  
                                                           
         

               
                                     
                                                               
           
                                             
                                                           
         
     
 

                 
            
             
                 
                                  
                                                          
                              
                                         
                                   

            
                                                
                                               
                                        
                                                                
                   
                                                                          
                                
           
     

            
                                                 
                                               
                                      
                   
                                                              
                                
           
     

            
                                               
                                               
                                      
                   
                                                            
                                
           
     

                                                                                                              
                                                                             
                                                                                        
                                                 
                                                                               

                            
                                                 
                                                          

                               
                                                     
                                                             

                                   

                        
                                                                                             
                                                                                        
                                                                                             
                                                                                        
                                                                                   
                                                                                        
                                                                                             
                                                                                        
                                                                                             
                 

                                                          
                                                       
             
         

           
     

                                            
                                                                                     
                    
                                       
                                                                       
                                                                                  
                                                                              
                           
                                                                                                 
                                        
                   
             
          
     
                                           
                                                                                     
                    
                                       
                                                                      
                                                                                  
                                                                              
                           
                                                                                                
                                        
                   
             
          
     

                                                                                      
                                                                                      
                                                                                      

                                                 
            
                                                           
                                               
                                                
                                                
                   
                                                               
                                
           
     

                                                                                    
                                                                                    
                                                                                    

                               
                                               
          
            
                               
      
                               
                                               
          
            
                               
      
                               
                                               
          
            
                               
      
                              
                                              
          
            
                               
      
                              
                                              
          
            
                               
      
                              
                                              
          
            
                               
      

                                                                                     
                                                                                        
                                                                        
         
                                         
     
                          
     

            
                                                                             
                                                         
                                              
                   
                                                              
                               
           
     

            
                                                                             
                                                         
                                              
                   
                                                              
                               
           
     

            
                                                                             
                                                          
                                              
                   
                                                               
                               
           
     

            
                                                    
                                              
                   
                                                          
                               
           
     

            
                                                    
                                              
                   
                                                          
                               
           
     

            
                                                     
                                              
                   
                                                           
                               
           
     
 
