//! Functions for computing gradients of image intensities.

use crate::definitions::{HasBlack, Image};
use crate::filter::filter_clamped;
use crate::kernel::{
    self, Kernel, PREWITT_HORIZONTAL_3X3, PREWITT_VERTICAL_3X3, SCHARR_HORIZONTAL_3X3,
    SCHARR_VERTICAL_3X3, SOBEL_HORIZONTAL_3X3, SOBEL_VERTICAL_3X3,
};
use crate::map::{ChannelMap, WithChannel};
use image::{GenericImage, GenericImageView, GrayImage, Luma, Pixel};
use itertools::multizip;

/// A special version of [`gradients`] function for grayscale images which doesn't require giving a
/// pixel mapping function.
pub fn gradients_grayscale(
    image: &GrayImage,
    horizontal_kernel: Kernel<i32>,
    vertical_kernel: Kernel<i32>,
) -> Image<Luma<u16>> {
    gradients(image, horizontal_kernel, vertical_kernel, |p| p)
}

// TODO: Returns directions as well as magnitudes.
// TODO: Support filtering without allocating a fresh image - filtering functions could
// TODO: take some kind of pixel-sink. This would allow us to compute gradient magnitudes
// TODO: and directions without allocating intermediates for vertical and horizontal gradients.
//
/// Computes per-channel gradients using the given horizontal and vertical kernels and calls `f`
/// to compute each output pixel.
///
/// # Examples
       
                         
                  
                             
                 
                                        
                                  
                          
                    
                 
   
                                               
                                                  
                                                   
                           
                                        
                                        
                                       
      
   
                                                   
                                                
                                                 
                                                 
                                                
      
   
                                                         
                                                     
   
                      
                                                                     
                        
      
   
                                                      
                                         
                                              
                
                
               
      
   
                      
                                                                   
                                                
                        
           
                     
      
   
                                                                
                                            
                                             
                   
                   
                  
      
   
                      
                                                                   
                                                           
                       
           
                    
      
       
pub fn gradients<P, F, Q>(
    image: &Image<P>,
    horizontal_kernel: Kernel<i32>,
    vertical_kernel: Kernel<i32>,
    f: F,
) -> Image<Q>
where
    P: Pixel<Subpixel = u8> + WithChannel<u16> + WithChannel<i16>,
    Q: Pixel,
    ChannelMap<P, u16>: HasBlack,
    F: Fn(ChannelMap<P, u16>) -> Q,
{
    let horizontal = filter_clamped::<_, _, i16>(image, horizontal_kernel);
    let vertical = filter_clamped::<_, _, i16>(image, vertical_kernel);

    let (width, height) = image.dimensions();
    let mut out = Image::<Q>::new(width, height);

                                                                                                                       
    for y in 0..height {
        for x in 0..width {
                            
                       
                                                                                 
                                                        
                           
                                                                    
                                                                                              
                                                                                     
            let (h, v) = unsafe {
                (
                    horizontal.unsafe_get_pixel(x, y),
                    vertical.unsafe_get_pixel(x, y),
                )
            };
            let mut p = ChannelMap::<P, u16>::black();

            for (h, v, p) in multizip((h.channels(), v.channels(), p.channels_mut())) {
                *p = gradient_magnitude(*h as f32, *v as f32);
            }

                            
                       
                                                                                       
                                                        
                           
                                                                    
                                                   
            unsafe {
                out.unsafe_put_pixel(x, y, f(p));
            }
        }
    }

    out
}

#[inline]
fn gradient_magnitude(dx: f32, dy: f32) -> u16 {
    (dx.powi(2) + dy.powi(2)).sqrt() as u16
}

                                                        
                                          
pub fn horizontal_sobel(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, SOBEL_HORIZONTAL_3X3)
}

                                                      
                                        
pub fn vertical_sobel(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, SOBEL_VERTICAL_3X3)
}

                                                         
                                          
pub fn horizontal_scharr(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, SCHARR_HORIZONTAL_3X3)
}

                                                       
                                        
pub fn vertical_scharr(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, SCHARR_VERTICAL_3X3)
}

                                                          
                                          
pub fn horizontal_prewitt(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, PREWITT_HORIZONTAL_3X3)
}

                                                        
                                        
pub fn vertical_prewitt(image: &GrayImage) -> Image<Luma<i16>> {
    filter_clamped(image, PREWITT_VERTICAL_3X3)
}

                                                                        
pub fn sobel_gradients(image: &GrayImage) -> Image<Luma<u16>> {
    gradients_grayscale(
        image,
        kernel::SOBEL_HORIZONTAL_3X3,
        kernel::SOBEL_VERTICAL_3X3,
    )
}

                                                                          
pub fn prewitt_gradients(image: &GrayImage) -> Image<Luma<u16>> {
    gradients_grayscale(
        image,
        kernel::PREWITT_HORIZONTAL_3X3,
        kernel::PREWITT_VERTICAL_3X3,
    )
}

                                                                    
                                 
   
              
       
/// # extern crate image;
/// # #[macro_use]
/// # extern crate imageproc;
/// # fn main() {
/// use imageproc::gradients::{sobel_gradient_map};
/// use image::Luma;
/// use std::cmp;
///
/// // A shallow horizontal gradient in the red
/// // channel, a steeper vertical gradient in the
/// // blue channel, constant in the green channel.
/// let input = rgb_image!(
///     [0, 5, 0], [1, 5, 0], [2, 5, 0];
///     [0, 5, 2], [1, 5, 2], [2, 5, 2];
///     [0, 5, 4], [1, 5, 4], [2, 5, 4]
/// );
///
/// // Computing independent per-channel gradients.
/// let channel_gradient = rgb_image!(type: u16,
///     [ 4,  0,  8], [ 8,  0,  8], [ 4,  0,  8];
///     [ 4,  0, 16], [ 8,  0, 16], [ 4,  0, 16];
///     [ 4,  0,  8], [ 8,  0,  8], [ 4,  0,  8]
/// );
///
/// assert_pixels_eq!(
///     sobel_gradient_map(&input, |p| p),
///     channel_gradient
/// );
///
/// // Defining the gradient of an RGB image to be the
/// // mean of its per-channel gradients.
/// let mean_gradient = gray_image!(type: u16,
///     4, 5, 4;
///     6, 8, 6;
///     4, 5, 4
/// );
///
/// assert_pixels_eq!(
///     sobel_gradient_map(&input, |p| {
///         let mean = (p[0] + p[1] + p[2]) / 3;
///         Luma([mean])
///     }),
///     mean_gradient
/// );
///
/// // Defining the gradient of an RGB image to be the pixelwise
/// // maximum of its per-channel gradients.
/// let max_gradient = gray_image!(type: u16,
///      8,  8,  8;
///     16, 16, 16;
///      8,  8,  8
/// );
///
/// assert_pixels_eq!(
///     sobel_gradient_map(&input, |p| {
///         let max = cmp::max(cmp::max(p[0], p[1]), p[2]);
///         Luma([max])
///     }),
///     max_gradient
/// );
/// # }
pub fn sobel_gradient_map<P, F, Q>(image: &Image<P>, f: F) -> Image<Q>
where
    P: Pixel<Subpixel = u8> + WithChannel<u16> + WithChannel<i16>,
    Q: Pixel,
    ChannelMap<P, u16>: HasBlack,
    F: Fn(ChannelMap<P, u16>) -> Q,
{
    gradients(
        image,
        kernel::SOBEL_HORIZONTAL_3X3,
        kernel::SOBEL_VERTICAL_3X3,
        f,
    )
}

            
           
                                      
                             
                                               

                 
                    

           
                                              
                                                          
                                                             

                          
                      
                       
                                             
                                           
                     
              
                    
          
     
           
                                               
                                                          
                                                             

                          
                      
                       
                                              
                                            
                     
              
                    
          
     
           
                                                
                                                          
                                                             

                          
                      
                       
                                               
                                             
                     
              
                    
          
     
           
                                                
                                                          
                                                             

                          
                      
                       
                                               
                                             
                     
              
                    
          
     

           
                                               
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                            
                                              
     

           
                             
                                                        
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                                     
                                              
     

           
                                             
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                          
                                              
     

           
                             
                                                      
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                                   
                                              
     

           
                                                
                                
                    
                    
                     

                                             
                          
                          
                           

                                                                             
                                              
     

           
                             
                                                         
                                
                    
                    
                     

                                             
                          
                          
                           

                                                                                      
                                              
     

           
                                              
                                
                    
                    
                     

                                             
                          
                          
                           

                                                                           
                                              
     

           
                             
                                                       
                                
                    
                    
                     

                                             
                          
                          
                           

                                                                                    
                                              
     

           
                                                 
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                              
                                              
     

           
                             
                                                          
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                                       
                                              
     

           
                             
                                               
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                            
                                              
     

           
                             
                                                        
                                
                    
                    
                     

                                             
                       
                       
                        

                                                                                     
                                              
     

           
                                                 
                                
                    
                    
                     

                                             
                      
                      
                       

                                                                              
                                              
     

           
                             
                                                          
                                
                    
                    
                     

                                             
                      
                      
                       

                                                                                       
                                              
     

           
                                               
                                
                    
                    
                     

                                             
                    
                    
                     

                                                                            
                                              
     

           
                             
                                                        
                                
                    
                    
                     

                                             
                    
                    
                     

                                                                                     
                                              
     
 

                 
            
             
                 
                                       
                                   

            
                                               
                                               
                   
                                      
                       
                                             
                                           
                      
              
                                 
           
     
 
