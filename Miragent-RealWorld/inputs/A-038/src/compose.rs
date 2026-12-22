//! Functions for composing one or more images.

use std::cmp::min;

use image::Pixel;
use image::math::Rect;

use crate::definitions::Image;

/// Crops an image to a given rectangle.
///
/// # Panics
///
/// - If `rect.x + rect.width > image.width()`
/// - If `rect.y + rect.height > image.height()`
///
/// # Examples
       
                                 
                          
                              
   
                            
                         
                         
                         
                         
                         
                          
   
                                                                       
   
                                    
             
             
               
       
pub fn crop<P>(image: &Image<P>, rect: Rect) -> Image<P>
where
    P: Pixel,
{
    assert!(rect.x + rect.width <= image.width());
    assert!(rect.y + rect.height <= image.height());

    Image::from_fn(rect.width, rect.height, |x, y| {
        *image.get_pixel(rect.x + x, rect.y + y)
    })
}
#[cfg(feature = "rayon")]
                                               
pub fn crop_parallel<P>(image: &Image<P>, rect: Rect) -> Image<P>
where
    P: Pixel + Send + Sync,
    P::Subpixel: Send + Sync,
{
    assert!(rect.x + rect.width <= image.width());
    assert!(rect.y + rect.height <= image.height());

    Image::from_par_fn(rect.width, rect.height, |x, y| {
        *image.get_pixel(rect.x + x, rect.y + y)
    })
}

/// Horizontally flips an image.
///
/// # Examples
       
                                            
                              
   
                            
                         
                         
                         
                         
                         
                          
   
                                          
   
                                    
                         
                         
                         
                         
                         
                           
       
pub fn flip_horizontal<P>(image: &Image<P>) -> Image<P>
where
    P: Pixel,
{
    let mut out = image.clone();
    flip_horizontal_mut(&mut out);
    out
}
                                                   
pub fn flip_horizontal_mut<P>(image: &mut Image<P>)
where
    P: Pixel,
{
    for y in 0..image.height() {
        for x in 0..(image.width() / 2) {
            let flipped_x = image.width() - x - 1;

            let pixel = *image.get_pixel(x, y);
            let flipped_pixel = *image.get_pixel(flipped_x, y);

            image.put_pixel(x, y, flipped_pixel);
            image.put_pixel(flipped_x, y, pixel);
        }
    }
}

/// Vertically flips an image.
///
/// # Examples
       
                                          
                              
   
                            
                         
                         
                         
                         
                         
                          
   
                                        
   
                                    
                         
                         
                         
                         
                         
                           
       
pub fn flip_vertical<P>(image: &Image<P>) -> Image<P>
where
    P: Pixel,
{
    let mut out = image.clone();
    flip_vertical_mut(&mut out);
    out
}
                                                 
pub fn flip_vertical_mut<P>(image: &mut Image<P>)
where
    P: Pixel,
{
    for y in 0..(image.height() / 2) {
        for x in 0..image.width() {
            let flipped_y = image.height() - y - 1;

            let pixel = *image.get_pixel(x, y);
            let flipped_pixel = *image.get_pixel(x, flipped_y);

            image.put_pixel(x, y, flipped_pixel);
            image.put_pixel(x, flipped_y, pixel);
        }
    }
}

/// Replaces the pixels in the `bottom` image with the pixels from the top image starting from the
/// given `(x, y)` coordinates in the `bottom` image and starting from `(0, 0)` in the `top` image.
///
/// # Panics
///
/// - If `x >= bottom.width()`
/// - If `y >= bottom.height()`
///
/// # Examples
       
                                    
                              
   
                             
                         
                         
                         
                         
                         
                          
   
                          
             
             
              
   
                                                
   
                                     
                         
                         
                         
                         
                         
                           
       
pub fn replace<P>(bottom: &Image<P>, top: &Image<P>, x: u32, y: u32) -> Image<P>
where
    P: Pixel,
{
    let mut bottom = bottom.clone();
    replace_mut(&mut bottom, top, x, y);
    bottom
}
                                           
pub fn replace_mut<P>(bottom: &mut Image<P>, top: &Image<P>, x: u32, y: u32)
where
    P: Pixel,
{
    assert!(x < bottom.width());
    assert!(y < bottom.height());

    let x_end = min(bottom.width(), x.saturating_add(top.width()));
    let y_end = min(bottom.height(), y.saturating_add(top.height()));

    for y_bot in y..y_end {
        for x_bot in x..x_end {
            bottom.put_pixel(x_bot, y_bot, *top.get_pixel(x_bot - x, y_bot - y));
        }
    }
}

/// Blends the pixels in the `bottom` image with the pixels from the top image starting from the
/// given `(x, y)` coordinates in the `bottom` image and starting from `(0, 0)` in the `top` image.
///
/// # Panics
///
/// - If `x >= bottom.width()`
/// - If `y >= bottom.height()`
///
/// # Examples
       
                                    
                                      
                     
   
                                                            
                                                         
   
                                               
   
                                
       
pub fn overlay<P>(bottom: &Image<P>, top: &Image<P>, x: u32, y: u32) -> Image<P>
where
    P: Pixel,
{
    let mut bottom = bottom.clone();
    overlay_mut(&mut bottom, top, x, y);
    bottom
}
                                           
pub fn overlay_mut<P>(bottom: &mut Image<P>, top: &Image<P>, x: u32, y: u32)
where
    P: Pixel,
{
    assert!(x < bottom.width());
    assert!(y < bottom.height());

    let x_end = min(bottom.width(), x.saturating_add(top.width()));
    let y_end = min(bottom.height(), y.saturating_add(top.height()));

    for y_bot in y..y_end {
        for x_bot in x..x_end {
            let mut bottom_pixel = *bottom.get_pixel(x_bot, y_bot);
            let top_pixel = top.get_pixel(x_bot - x, y_bot - y);

            bottom_pixel.blend(top_pixel);

            bottom.put_pixel(x_bot, y_bot, bottom_pixel);
        }
    }
}

            
           
                 

           
                                            
                                
                       
                       
                        
          
                       
                   
                  
                     
                     
                         
                          
              
          

                                                         
     

           
                   
                                                      
                                            
                     
                   
                  
                     
                     
                         
                          
              
          
     

                             
           
                                     
                                
                       
                       
                        
          
                         
                 
                 
                     
                      
          

                                                                           
     

           
                                           
                                
                    
                   
          
                                   
                    
                   
          

                                                             

                                          
                                            
                                               
     

           
                                         
                                
                    
                    
                   
          
                                   
                    
                    
                   
          

                                                           

                                          
                                          
                                               
     

           
                                           
                                 
                    
                    
                   
          
                              
                 
                
          
                                   
                    
                    
                   
          

                                                                  

                                            
                                                 
                                                
     

           
                   
                                                        
                                                 
                                 
                                             
     

           
                                         
                                 
                    
                    
                   
          
                              
                     
                    
          
                                   
                    
                    
                     
          

                                                                  

                                            
                                                 
                                                
     

           
                   
                                                        
                                     
                 
                
          
                                 
                                             
     
 

                 
            
               
                 
                                               
                    
                             

               
               
                                                               
                                                              
           
                                              
                                            

                           
                               
                                    
                                            
                                                     
                      
                 
             

                                              
                                                
                                              
         

               
                                                             
                                                              
           
                                            
                                            

                           
                               
                                    
                                            
                                                     
                      
                 
             

                                              
                                              
                                              
         

               
                                                  
                                                               
                          
                          
                               
                               
           
                                            
                          
                          
                                           
                                           

                             
                  
                  
                              
                               
              
                                         

                                                                
                                 
                                     
                                                                                            
                 
             
         

               
                                                        
                                                                
                                                             
                          
                          
           
                                               
                           
                           

                                                        
                                                  
                                                       
                                                      
         

               
                                                        
                                                                
                                                             
                          
                          
           
                                               
                           
                           

                                                        
                                                  
                                                       
                                                      
         
     
 
