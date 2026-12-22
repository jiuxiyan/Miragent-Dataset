//! Line detection via the [Hough transform].
//!
                                                                    

use crate::definitions::Image;
use crate::drawing::draw_line_segment_mut;
use crate::suppress::suppress_non_maximum;
use image::{GenericImage, GenericImageView, GrayImage, Luma, Pixel};
use std::f32;

/// A detected line, in polar coordinates.
#[derive(Copy, Clone, Debug, PartialEq)]
pub struct PolarLine {
    /// Signed distance of the line from the origin (top-left of the image), in pixels.
    pub r: f32,
    /// Clockwise angle in degrees between the x-axis and the line.
    /// Always between 0 and 180.
    pub angle_in_degrees: u32,
}

/// Options for Hough line detection.
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
pub struct LineDetectionOptions {
    /// Number of votes required to be detected as a line.
    pub vote_threshold: u32,
    /// Non-maxima suppression is applied to accumulator buckets before
    /// returning lines. Only lines which have the greatest vote in the
    /// block centred on them of side length `2 * suppression_radius + 1`
    /// are returned. Set to `0` if you don't want to apply non-maxima suppression.
    pub suppression_radius: u32,
}

/// Detects lines in a binary input image using the Hough transform.
///
/// Points are considered to be in the foreground (and thus vote for lines)
/// if their intensity is non-zero.
///
/// See ./examples/hough.rs for example usage.
pub fn detect_lines(image: &GrayImage, options: LineDetectionOptions) -> Vec<PolarLine> {
    let (width, height) = image.dimensions();

    // The maximum possible radius is the diagonal of the image.
    let rmax = ((width * width + height * height) as f64).sqrt() as i32;

    // Measure angles in degrees, and use bins of width 1 pixel and height 1 degree.
    // We use the convention that distances are positive for angles in (0, 180] and
    // negative for angles in [180, 360).
    let mut acc: Image<Luma<u32>> = Image::new(2 * rmax as u32 + 1, 180u32);

    // Precalculate values of (cos(m), sin(m))
    let lut: Vec<(f32, f32)> = (0..180u32)
        .map(|deg| (deg as f32).to_radians())
        .map(f32::sin_cos)
        .collect();

    for y in 0..height {
        for x in 0..width {
            let p = unsafe { image.unsafe_get_pixel(x, y)[0] };

            if p > 0 {
                for (m, (s, c)) in lut.iter().enumerate() {
                    let r = (x as f32) * c + (y as f32) * s;
                    let d = r as i32 + rmax;

                    if d <= 2 * rmax && d >= 0 {
                        unsafe {
                            let vote_incr = acc.unsafe_get_pixel(d as u32, m as u32)[0] + 1;
                            acc.unsafe_put_pixel(d as u32, m as u32, Luma([vote_incr]));
                        }
                    }
                }
            }
        }
    }

    let acc_sup = suppress_non_maximum(&acc, options.suppression_radius);

    let mut lines = Vec::new();

    for m in 0..acc_sup.height() {
        for r in 0..acc_sup.width() {
            let votes = unsafe { acc_sup.unsafe_get_pixel(r, m)[0] };
            if votes >= options.vote_threshold {
                let line = PolarLine {
                    r: (r as i32 - rmax) as f32,
                    angle_in_degrees: m,
                };
                lines.push(line);
            }
        }
    }

    lines
}

/// Draws each element of `lines` on `image` in the provided `color`.
///
/// See ./examples/hough.rs for example usage.
pub fn draw_polar_lines<P>(image: &Image<P>, lines: &[PolarLine], color: P) -> Image<P>
where
    P: Pixel,
{
    let mut out = image.clone();
    draw_polar_lines_mut(&mut out, lines, color);
    out
}
                                                    
pub fn draw_polar_lines_mut<P>(image: &mut Image<P>, lines: &[PolarLine], color: P)
where
    P: Pixel,
{
    for line in lines {
        draw_polar_line(image, *line, color);
    }
}

fn draw_polar_line<P>(image: &mut Image<P>, line: PolarLine, color: P)
where
    P: Pixel,
{
    if let Some((s, e)) = intersection_points(line, image.width(), image.height()) {
        draw_line_segment_mut(image, s, e, color);
    }
}

/// Returns the intersection points of a `PolarLine` with an image of given width and height,
/// or `None` if the line and image bounding box are disjoint. The x value of an intersection
/// point lies within the closed interval [0, image_width] and the y value within the closed
/// interval [0, image_height].
pub fn intersection_points(
    line: PolarLine,
    image_width: u32,
    image_height: u32,
) -> Option<((f32, f32), (f32, f32))> {
    let r = line.r;
    let m = line.angle_in_degrees;
    let w = image_width as f32;
    let h = image_height as f32;

    // Vertical line
    if m == 0 {
        return if r >= 0.0 && r <= w {
            Some(((r, 0.0), (r, h)))
        } else {
            None
        };
    }

    // Horizontal line
    if m == 90 {
        return if r >= 0.0 && r <= h {
            Some(((0.0, r), (w, r)))
        } else {
            None
        };
    }

    let theta = (m as f32).to_radians();
    let (sin, cos) = theta.sin_cos();

    let right_y = cos.mul_add(-w, r) / sin;
    let left_y = r / sin;
    let bottom_x = sin.mul_add(-h, r) / cos;
    let top_x = r / cos;

    let mut start = None;

    if right_y >= 0.0 && right_y <= h {
        let right_intersect = (w, right_y);
        start = Some(right_intersect);
    }

    if left_y >= 0.0 && left_y <= h {
        let left_intersect = (0.0, left_y);
        if let Some(s) = start {
            return Some((s, left_intersect));
        }
        start = Some(left_intersect);
    }

    if bottom_x >= 0.0 && bottom_x <= w {
        let bottom_intersect = (bottom_x, h);
        if let Some(s) = start {
            return Some((s, bottom_intersect));
        }
        start = Some(bottom_intersect);
    }

    if top_x >= 0.0 && top_x <= w {
        let top_intersect = (top_x, 0.0);
        if let Some(s) = start {
            return Some((s, top_intersect));
        }
    }

    None
}

            
           
                 
                                 

                        
                                                 
                                                   
       
                                  
                              
                                     
                                                                
                                                                            
                  

                                                                      
                                      
                          
                                                                            
                     
                  
             
                                
                                                          
             
                                
                                                            
             
         
     

                                                        
           
                                                   
                   
                         
                                
                           
                           
                                        
                  
                   
                  
              
                                           
          
                     
                         
                                
                           
                           
                                         
                  
                   
                  
              
                                            
          
                                   
                         
                                
                           
                           
                                         
                  
                   
                  
              
                                           
          
                                   
                         
                                
                           
                           
                                          
                  
                   
                  
              
                                           
          
                                                                                         
                               
                         
                                
                           
                           
                                          
                  
                   
                   
              
                                             
          
     

           
                                                       
                                      
                         
                                
                           
                           
                                        
                  
                   
                  
              
                                           
          
                                 
                         
                                
                           
                           
                                        
                  
                  
                   
              
                 
          
                                        
                         
                                
                           
                           
                                         
                  
                  
                   
              
                                           
          
                                   
                         
                                
                           
                           
                                         
                  
                   
                  
              
                 
          
                            
                         
                                
                           
                           
                                         
                  
                   
                  
              
                                                                   
          
     

                                                        
           
                                                       
                   
                         
                                
                           
                            
                                        
                  
                   
                  
              
                 
          
                     
                         
                                
                           
                            
                                         
                  
                  
                   
              
                 
          
                            
                         
                                
                           
                            
                                          
                  
                   
                  
              
                                                                     
          
     

                            
                             
                             
                             
                             
                             
                            
                                                         
                                  
                                              
                        
                                         
         
                         
                                         
         
             
     

           
                                                  
                                                        
                                            
                               
                                  
          
                                                     
                                      
     

           
                                                  
                                                        
                                            
                               
                                  
          
                                                     
                                      
                               
                                 
                                              
     

                             
                   
                    
               
                              
                        
                    
                                                      
                        
                       
                       
                  
                                 
              
                  
          
             
     

           
                                     
                                                                     
                                   
                          
                          
                          
                          
                           
                                            
     

           
                                   
                                                                    
                                   
                          
                          
                          
                          
                           
                                            
     

           
                                                   
                                                                     
                                   
                          
                          
                          
                          
                           
                                            
     

           
                                                   
                                                                      
                                   
                          
                          
                          
                          
                           
                                            
     

                                   
                                                
                                              
                   
                        
                                                    
                                       
                                          
                  
                                                                                     
                                                             
                                              

                                       
                                                   
                                                                                    
             
          
     

                                                   
                                                       
                                                       
                                                         
 

                 
            
             
                 
                                 
                                   

                                     
                                                
                    
                                       
                                                    
                                       
                                          
                  
                                                         
                                
                               
                               
                              
                                                 
                      
                                  
                  

                           
                                                              
                                     
                   
             
          
     

                                                           
                                                               
                                                                 

                                                         
                                                  
                                 
                             
                    
                           
             
          
     

            
                                            
                                         

                                            
                               
                                  
          

                   
                                                      
                             
           
     
 
