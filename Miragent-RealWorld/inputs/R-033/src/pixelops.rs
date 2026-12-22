//! Pixel manipulations.

use crate::definitions::Clamp;
use image::Pixel;

/// Adds pixels with the given weights. Results are clamped to prevent arithmetical overflows.
///
/// # Examples
       
                         
                             
                 
                   
                                          
   
                                       
                                         
   
                                                  
                                       
       
       
pub fn weighted_sum<P: Pixel>(left: P, right: P, left_weight: f32, right_weight: f32) -> P
where
    P::Subpixel: Into<f32> + Clamp<f32>,
{
    left.map2(&right, |p, q| {
        weighted_channel_sum(p, q, left_weight, right_weight)
    })
}

/// Equivalent to `weighted_sum(left, right, left_weight, 1 - left_weight)`.
///
/// # Examples
       
                         
                             
                 
                   
                                         
   
                                       
                                         
   
                                            
                                       
       
       
pub fn interpolate<P: Pixel>(left: P, right: P, left_weight: f32) -> P
where
    P::Subpixel: Into<f32> + Clamp<f32>,
{
    weighted_sum(left, right, left_weight, 1.0 - left_weight)
}

#[inline(always)]
fn weighted_channel_sum<C>(left: C, right: C, left_weight: f32, right_weight: f32) -> C
where
    C: Into<f32> + Clamp<f32>,
{
    Clamp::clamp(left.into() * left_weight + right.into() * right_weight)
}

            
           
                 

           
                                    
                   
                                                                     
                      
                                                                     
                  
                                                                        
     
 

                 
            
             
                 
                           
                                   

            
                                                
                   
                                                          
                                                           
                                             
                                              
                                                                            
          
     

            
                                                 
                   
                                               
                                                
                                             
                                              
                                                                            
          
     

            
                                               
                   
                                                          
                                                           
                                             
                                                             
          
     

            
                                                
                   
                                               
                                                
                                             
                                                             
          
     
 
