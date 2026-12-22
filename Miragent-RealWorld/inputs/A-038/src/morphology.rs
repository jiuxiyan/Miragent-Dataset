//! Functions for computing [morphological operators].
//!
                                                                                  

use crate::{
    distance_transform::{DistanceFrom, Norm, distance_transform_impl, distance_transform_mut},
    point::Point,
};
use image::{GrayImage, Luma};
use itertools::Itertools;

/// Sets all pixels within distance `k` of a foreground pixel to white.
///
/// A pixel is treated as belonging to the foreground if it has non-zero intensity.
///
/// # Examples
       
                         
                  
                             
                 
                         
                                      
                                            
   
                            
                              
                              
                              
                              
                             
      
   
              
                                 
                              
                              
                              
                              
                             
      
   
                                                               
   
              
      
                                                                                         
                                                                                            
                                 
                             
                             
                             
                             
                            
      
   
                                                               
   
                
                                   
                             
                             
                             
                             
                            
      
   
                                                                   
       
       
pub fn dilate(image: &GrayImage, norm: Norm, k: u8) -> GrayImage {
    let mut out = image.clone();
    dilate_mut(&mut out, norm, k);
    out
}
                                          
pub fn dilate_mut(image: &mut GrayImage, norm: Norm, k: u8) {
    distance_transform_mut(image, norm);
    for p in image.iter_mut() {
        *p = if *p <= k { 255 } else { 0 };
    }
}

/// Sets all pixels within distance `k` of a background pixel to black.
///
/// A pixel is treated as belonging to the foreground if it has non-zero intensity.
///
/// # Examples
       
                         
                  
                             
                 
                         
                                     
                                            
   
                            
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                
      
   
                                                            
                                                            
                                      
                                
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                
      
   
                                                             
   
              
      
                                                                                         
                                                                                            
                                
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                
      
   
                                                             
   
                                                                  
                                                                     
                                  
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                 
                                                
      
   
                                                                 
       
       
pub fn erode(image: &GrayImage, norm: Norm, k: u8) -> GrayImage {
    let mut out = image.clone();
    erode_mut(&mut out, norm, k);
    out
}
                                         
pub fn erode_mut(image: &mut GrayImage, norm: Norm, k: u8) {
    distance_transform_impl(image, norm, DistanceFrom::Background);
    for p in image.iter_mut() {
        *p = if *p <= k { 0 } else { 255 };
    }
}

/// Erosion followed by dilation.
///
/// See the [`erode()`] and [`dilate()`]
/// documentation for definitions of dilation and erosion.
///
/// # Examples
       
                         
                  
                             
                 
                                    
                                            
   
                                                         
                            
                                
                                
                                
                                
                               
      
   
                                   
                                
                                
                                
                                
                               
      
   
                      
                                    
                    
      
   
                                      
                           
                                
                                
                                
                                
                               
      
   
                      
                                   
            
      
       
       
pub fn open(image: &GrayImage, norm: Norm, k: u8) -> GrayImage {
    let mut out = image.clone();
    open_mut(&mut out, norm, k);
    out
}
                                        
pub fn open_mut(image: &mut GrayImage, norm: Norm, k: u8) {
    erode_mut(image, norm, k);
    dilate_mut(image, norm, k);
}

/// Dilation followed by erosion.
///
/// See the [`erode()`] and [`dilate()`]
/// documentation for definitions of dilation and erosion.
///
/// # Examples
       
                         
                  
                             
                 
                                     
                                            
   
                                               
                                 
                           
                           
                           
                          
      
   
                                        
                           
                           
                           
                          
      
   
                      
                                          
                         
      
   
                                     
                                 
                                
                                
                                
                                
                               
      
   
                      
                                          
                  
      
   
                                               
                                                     
                              
                          
                                
                                
                                
                                
                               
      
   
                      
                                   
           
      
   
                                                           
                                                          
                                                        
                                        
                                
                                
                                
                                
                               
      
   
                                               
                                
                                
                                
                                
                               
      
   
                      
                                                 
                                
      
       
       
pub fn close(image: &GrayImage, norm: Norm, k: u8) -> GrayImage {
    let mut out = image.clone();
    close_mut(&mut out, norm, k);
    out
}
                                         
pub fn close_mut(image: &mut GrayImage, norm: Norm, k: u8) {
    dilate_mut(image, norm, k);
    erode_mut(image, norm, k);
}

/// A mask used in grayscale morphological operations.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Mask {
    /// For any optimisation/arithmetic purposes, it is guaranteed that:
    /// - all the integer values will be strictly between -512 and 512
    /// - all tuples will be sorted in reverse lexicographic order, line by line ((-1,-1),(0,-1),(1,-1),(-1,0),(0,0),...)
    /// - no tuple shall appear twice
    elements: Vec<Point<i16>>,
}

macro_rules! lines {
    ($mask:expr) => {
        $mask
            .elements
            .iter()
            .chunk_by(|p| p.y)
            .into_iter()
            .map(|(y, line)| (y, line.map(|p| p.x)))
    };
}

impl Mask {
    /// Creates a mask containing the points `(x, y) - (center_x, center_y)` for each `(x, y)` with non-zero intensity in `image`.
    ///
    /// Mask contents are represented using signed integers, so `(center_x, center_y)` is not required to be within bounds for `image`. However, `image`
    /// is restricted to have a side length of at most 511 pixels.
    ///
    /// # Panics
    /// If `image.width() >= 512` or `image.height() >= 512`.
    pub fn from_image(image: &GrayImage, center_x: u8, center_y: u8) -> Self {
        assert!(
            image.width() < 512,
            "the input image must be at most 511 pixels wide"
        );
        assert!(
            image.height() < 512,
            "the input image must be at most 511 pixels high"
        );
        let center = Point::new(center_x, center_y).to_i16();
        let elements = image
            .enumerate_pixels()
            .filter(|&(_, _, &p)| p[0] != 0)
            .map(|(x, y, _)| Point::new(x, y).to_i16())
            .map(|p| p - center)
            .collect();
        Self::new(elements)
    }

    fn new(elements: Vec<Point<i16>>) -> Self {
        assert!(elements.len() <= (511 * 511) as usize);
        debug_assert!(
            elements
                .iter()
                .tuple_windows()
                .all(|(a, b)| { if a.y == b.y { a.x < b.x } else { a.y < b.y } })
        );
        Self { elements }
    }

    /// Creates a square mask of side length `2 * radius + 1`.
    ///
    /// # Example
           
                             
                      
                                 
                     
                                        
       
                                                                       
                                 
                          
                          
                         
          
                                                                     
           
           
    pub fn square(radius: u8) -> Self {
        let radius = i16::from(radius);
        let range = -radius..=radius;
        let elements = range
            .clone()
            .cartesian_product(range)
            .map(|(y, x)| Point::new(x, y))
            .collect();
        Self::new(elements)
    }

    /// Creates a diamond-shaped mask containing all points with `L1` norm at most `radius`.
    ///
    /// # Example
           
                             
                      
                                 
                     
                                        
       
                                                                  
                                    
                          
                          
                         
          
                                                                         
       
                                                                    
                                    
                                    
                                    
                                    
                                    
                                   
          
                                                                         
           
           
    pub fn diamond(radius: u8) -> Self {
        let cap = 1 + 2 * usize::from(radius) * (usize::from(radius) + 1);
        let mut elements = Vec::with_capacity(cap);
        let radius = i16::from(radius);
        let points = (-radius..=radius)
            .flat_map(|y| ((y.abs() - radius)..=(radius - y.abs())).map(move |x| Point::new(x, y)));
        elements.extend(points);
        Self::new(elements)
    }

    /// Creates a disk-shaped mask containing all points with `L2` norm at most `radius`.
    ///
    /// When computing distances using the L2 norm we take the ceiling of the true values.
    /// This means that using the L2 norm gives the same results as the `L1` norm for `radius <= 2`.
    ///
    /// # Example
           
                             
                      
                                 
                     
                                        
       
                                                                                    
                                 
                                    
                                    
                                    
                                    
                                   
          
                                                                   
       
                                                        
                                 
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                   
           
           
    pub fn disk(radius: u8) -> Self {
        let radius_squared = u32::from(radius).pow(2);
        let half_widths_per_height = std::iter::successors(
            Some((-i16::from(radius), 0u8)),
            |&(last_height, last_half_width)| {
                if last_height == i16::from(radius) {
                    return None;
                };
                let next_height = last_height + 1;
                let height_squared = (u32::from(next_height.unsigned_abs())).pow(2);
                let next_half_width = if next_height <= 0 {
                    // upper part of the circle => increasing width
                    (u32::from(last_half_width)..)
                        .find(|x| (x + 1).pow(2) + height_squared > radius_squared)?
                } else {
                    // lower part of the circle => decreasing width
                    (0u32..=last_half_width.into())
                        .rev()
                        .find(|&x| x.pow(2) + height_squared <= radius_squared)?
                };
                Some((next_height, next_half_width.try_into().unwrap()))
            },
        );
        let cap = half_widths_per_height
            .clone()
            .map(|(_, half_width)| 2 * usize::from(half_width) + 1)
            .sum();
        let mut elements = Vec::with_capacity(cap);
        let points = half_widths_per_height.flat_map(|(y, half_width)| {
            (-i16::from(half_width)..=i16::from(half_width)).map(move |x| Point::new(x, y))
        });
        elements.extend(points);
        Self::new(elements)
    }
}

fn mask_reduce<F: Fn(u8, u8) -> u8>(
    image: &GrayImage,
    mask: &Mask,
    neutral: u8,
    operator: F,
) -> GrayImage {
    let mut result = GrayImage::from_pixel(image.width(), image.height(), Luma([neutral]));
    for (y, line_group) in lines!(mask) {
        let y = i64::from(y);
        let line = line_group.collect::<Vec<_>>();
        let input_rows = image
            .chunks(image.width() as usize)
            .skip(y.try_into().unwrap_or(0));
        let output_rows = result
            .chunks_mut(image.width() as usize)
            .skip((-y).try_into().unwrap_or(0));
        for (input_row, output_row) in input_rows.zip(output_rows) {
            for x in line.iter().copied() {
                let inputs = input_row.iter().skip(x.try_into().unwrap_or(0));
                let outputs = output_row.iter_mut().skip((-x).try_into().unwrap_or(0));
                for (&input, output) in inputs.zip(outputs) {
                    *output = operator(input, *output);
                }
            }
        }
    }
    result
}

/// Computes the morphologic dilation of `image` with the given mask.
///
/// For each input pixel, the output pixel will be the maximum of all pixels included
/// in the mask at that position. If the mask doesn't intersect any input pixel at some point,
/// it will default to a value of [`u8::MIN`].
///
/// # Examples
       
                         
                  
                             
                 
                         
                                                        
   
                            
                                   
                                   
                                   
                                   
                                  
      
   
                           
                                      
                                   
                                   
                                   
                                   
                                  
      
                                                                                    
   
                        
                                   
                                   
                                   
                                   
                                   
                                  
      
                                                                              
   
                          
                                     
                                   
                                   
                                   
                                   
                                  
      
                                                                                  
   
                              
                                       
                     
              
              
              
             
            
             
      
                                     
                                   
                                   
                                   
                                   
                                  
      
                                                                              
       
       
pub fn grayscale_dilate(image: &GrayImage, mask: &Mask) -> GrayImage {
    mask_reduce(image, mask, u8::MIN, u8::max)
}

/// Computes the morphologic erosion of `image` with the given mask.
///
/// For each input pixel, the output pixel will be the minimum of all pixels included
/// in the mask at that position. If the mask doesn't intersect any input pixel at some point,
/// it will default to a value of [`u8::MAX`].
///
/// # Examples
       
                         
                  
                             
                 
                         
                                                       
   
                            
                                   
                                   
                                   
                                   
                                  
      
   
                           
                                     
                                   
                                   
                                   
                                   
                                  
      
                                                                                  
   
                        
                                  
                                   
                                   
                                   
                                   
                                  
      
                                                                            
   
                          
                                    
                                   
                                   
                                   
                                   
                                  
      
                                                                                
   
                              
                                       
                     
              
              
              
             
            
             
      
                                    
                                   
                                   
                                   
                                   
                                  
      
                                                                            
       
       
pub fn grayscale_erode(image: &GrayImage, mask: &Mask) -> GrayImage {
    mask_reduce(image, mask, u8::MAX, u8::min)
}

/// Grayscale erosion followed by grayscale dilation.
///
/// See the [`grayscale_dilate()`]
/// and [`grayscale_erode()`]
/// documentation for definitions of dilation and erosion.
///
////// # Examples
       
                         
                  
                             
                 
                         
                                                      
   
                            
                                   
                                   
                                   
                                   
                                  
      
   
                                                         
                                                        
                                   
                                   
                                   
                                   
                                   
                                  
      
                                                                              
   
                                                                              
                                                                                     
       
       
pub fn grayscale_open(image: &GrayImage, mask: &Mask) -> GrayImage {
    grayscale_dilate(&grayscale_erode(image, mask), mask)
}

/// Grayscale dilation followed by grayscale erosion.
///
/// See the [`grayscale_dilate()`]
/// and [`grayscale_erode()`]
/// documentation for definitions of dilation and erosion.
///
////// # Examples
       
                         
                  
                             
                 
                         
                                                       
   
                            
                                   
                                   
                                   
                                   
                                  
      
   
                                                         
                                                               
                                   
                                   
                                   
                                   
                                   
                                  
      
                                                                               
   
                                                                               
                                                                                      
       
       
pub fn grayscale_close(image: &GrayImage, mask: &Mask) -> GrayImage {
    grayscale_erode(&grayscale_dilate(image, mask), mask)
}

            
           
                 

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  
                                          
     

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                 
                                
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                                  

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          

                                             
     

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  
                                          
     

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                 
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                 
                                
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                     
          
                                                  

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                             
     

           
                                   
                                
                                    
                                    
                                    
                                    
                                   
          
                                                    
                                          
     

           
                                   
                                
                                    
                                    
                                    
                                    
                                   
          
                                                    

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                   
                                
                                    
                                    
                                    
                                    
                                   
          
                                                    

                                   
                                    
                                    
                                    
                                    
                                   
          
                                             
     

           
                                   
                                
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                      
                                                     
          
                                                    

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                             
     

           
                                
                                
                                    
                                    
                                    
                                    
                                   
          
                                                
                                         
     

           
                                
                                
                                    
                                    
                                    
                                    
                                   
          
                                                

                                   
                                    
                                    
                                    
                                    
                                   
          
                                            
     

           
                                      
                                
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                                 

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                             
     

           
                                
                                
                                    
                                    
                                    
                                    
                                   
          
                                                
                                         
     

           
                                
                                
                                    
                                    
                                    
                                    
                                   
          
                                                

                                   
                                    
                                    
                                    
                                    
                                   
          
                                            
     

           
                                      
                                
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                                 

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                             
     

           
                                  
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  
                                         
     

           
                                  
                                
                                    
                                    
                                    
                                    
                                   
          
                                                  

                                   
                                    
                                    
                                    
                                    
                                   
          
                                            
     

           
                                        
                                
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          
                                                   

                                   
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                        
                                                       
          

                                             
     

           
                                        
                                         
                                
                                
                                
                               
          

                                               
                               
                               
                               
                              
          

                   
                                                    
                                                         
          
     

           
                                                       
                                    
                                
                                
                                
                               
          

                   
                                               
                                              
          
     

           
                                     
                                       
                                                                       
     

                                        
           
                                       
                                    
                                
                                
                                
                               
          
                                                     
     

           
                   
                                             
                                               
                                           
     

           
                       
                                        
                                                                        
                                                                         
                                                                     
     

           
                             
                                    
                         
                         
                        
          
                                                                        
     

           
                             
                                    
                                    
                                    
                                    
                                    
                                   
          
                                                                        
     

           
                             
                                    
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                        
     

           
                              
                                    
                         
                         
                        
          
                                                                         
     

           
                              
                                    
                                    
                                    
                                    
                                    
                                   
          
                                                                         
     

           
                              
                                    
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                         
     

           
                           
                                    
                         
                         
                        
          
                                                                      
     

           
                           
                                    
                                    
                                    
                                    
                                    
                                   
          
                                                                      
     

           
                           
                                    
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                      
     

           
                                  
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                              
     

           
                                          
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                         
     

           
                                          
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                         
     

           
                                         
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                        
     

           
                                         
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                        
     

           
                                       
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                      
     

           
                                       
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                      
     

           
                                          
                                    
                         
                      
                      
                       
                     
              
              
              
          
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                             
     

           
                                              
                                                          
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                                                          
                                                                          
                                                                          
                                                                          
                                                                          
                                                                          
                                                                         
          
                                                             
     

           
                                 
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                                                             
     

           
                                         
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                       
     

           
                                         
                                
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                       
     

           
                                        
                                
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                      
     

           
                                        
                                
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                      
     

           
                                      
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                    
     

           
                                      
                                
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                                    
     

           
                                         
                                    
                         
                      
                      
                       
                     
              
              
              
          
                                
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                 
                                             
                                             
                                             
                                             
                                             
                                             
                                            
          
                                                           
     

           
                                             
                                                          
                                
                                              
                                              
                                              
                                              
                                              
                                              
                                             
          
                                  
                                                                          
                                                                          
                                                                          
                                                                          
                                                                          
                                                                          
                                                                         
          
                                                            
     
 

                 
            
               
                 
                                                                       
                             

                                                
                                                       
                            
                    
                                     
                              
                                                                                   
                                             
              
                                           
                       
                           
     

               
               
                                          
                                                                     
                             
                             
           
                                         
         

               
                                    
                                                     
                             
                             
           
                                         
         

               
                                                        
                                 
         

               
                                                         
                                  
         

               
                                                      
                                            
                                                       
                                         
         
     
 

                 
            
             
                 
                  
                                 
                             

                              
                                             
                                                   
                             
                    
                           
             
          
     

            
                                          
                             
                   
                                                      
                               
          
     

            
                                           
                             
                   
                                                      
                               
          
     

            
                                             
                             
                   
                                                        
                               
          
     

            
                                                         
                                                                                   
                   
                                                          
                            
          
     

                                       
                                   
                    
                                       
                           
                                       
                                    
                  
             
          
     

                                                                     
                                                                       
                                                                 

                                           
                                                               
                    
                                       
                           
                                                                                               
                                 
                           
                                                      
                                         
                  
             
          
     

                              
                                                   
                        
                         
          
      
                              
                                                    
                        
                         
           
      
                              
                                                 
                        
                         
            
      
                              
                                                     
                        
                         
          
      
                              
                                                      
                        
                         
           
      
                              
                                                   
                        
                         
            
      
                              
                                                          
                        
                         
          
      
                              
                                                           
                        
                         
           
      

                              
                                                    
                         
                         
          
      
                              
                                                     
                         
                         
           
      
                              
                                                  
                         
                         
            
      
                              
                                                      
                         
                         
          
      
                              
                                                       
                         
                         
           
      
                              
                                                    
                         
                         
            
      
                              
                                                           
                         
                         
          
      
                              
                                                            
                         
                         
           
      
 
