//! Functions for suppressing non-maximal values.

use crate::definitions::{Image, Position, Score};
use image::{GenericImage, Luma, Primitive};
use std::cmp;

/// Returned image has zeroes for all inputs pixels which do not have the greatest
/// intensity in the (2 * radius + 1) square block centred on them.
/// Ties are resolved lexicographically.
pub fn suppress_non_maximum<I, C>(image: &I, radius: u32) -> Image<Luma<C>>
where
    I: GenericImage<Pixel = Luma<C>>,
    C: Primitive + Ord,
{
    let (width, height) = image.dimensions();
    let mut out: Image<Luma<C>> = Image::new(width, height);
    if width == 0 || height == 0 {
        return out;
    }

    // We divide the image into a grid of blocks of size r * r. We find the maximum
    // value in each block, and then test whether this is in fact the maximum value
    // in the (2r + 1) * (2r + 1) block centered on it. Any pixel that's not maximal
    // within its r * r grid cell can't be a local maximum so we need only perform
    // the (2r + 1) * (2r + 1) search once per r * r grid cell (as opposed to once
    // per pixel in the naive implementation of this algorithm).

    for y in (0..height).step_by(radius as usize + 1) {
        for x in (0..width).step_by(radius as usize + 1) {
            let mut best_x = x;
            let mut best_y = y;
            let mut mi = image.get_pixel(x, y)[0];

            // These mins are necessary for when radius > min(width, height)
            for cy in y..cmp::min(height, y + radius + 1) {
                for cx in x..cmp::min(width, x + radius + 1) {
                    let ci = unsafe { image.unsafe_get_pixel(cx, cy)[0] };
                    if ci < mi {
                        continue;
                    }
                    if ci > mi || (cx, cy) < (best_x, best_y) {
                        best_x = cx;
                        best_y = cy;
                        mi = ci;
                    }
                }
            }

            let x0 = best_x.saturating_sub(radius);
            let x1 = x;
            let x2 = cmp::min(width, x + radius + 1);
            let x3 = cmp::min(width, best_x + radius + 1);

            let y0 = best_y.saturating_sub(radius);
            let y1 = y;
            let y2 = cmp::min(height, y + radius + 1);
            let y3 = cmp::min(height, best_y + radius + 1);

            // Above initial r * r block
            let mut failed = contains_greater_value(image, best_x, best_y, mi, y0, y1, x0, x3);
            // Left of initial r * r block
            failed |= contains_greater_value(image, best_x, best_y, mi, y1, y2, x0, x1);
            // Right of initial r * r block
            failed |= contains_greater_value(image, best_x, best_y, mi, y1, y2, x2, x3);
            // Below initial r * r block
            failed |= contains_greater_value(image, best_x, best_y, mi, y2, y3, x0, x3);

            if !failed {
                unsafe { out.unsafe_put_pixel(best_x, best_y, Luma([mi])) };
            }
        }
    }

    out
}

/// Returns true if the given block contains a larger value than
/// the input, or contains an equal value with lexicographically
/// lesser coordinates.
#[allow(clippy::too_many_arguments)]
fn contains_greater_value<I, C>(
    image: &I,
    x: u32,
    y: u32,
    v: C,
    y_lower: u32,
    y_upper: u32,
    x_lower: u32,
    x_upper: u32,
) -> bool
where
    I: GenericImage<Pixel = Luma<C>>,
    C: Primitive + Ord,
{
    for cy in y_lower..y_upper {
        for cx in x_lower..x_upper {
            let ci = unsafe { image.unsafe_get_pixel(cx, cy)[0] };
            if ci < v {
                continue;
            }
            if ci > v || (cx, cy) < (x, y) {
                return true;
            }
        }
    }
    false
}

/// Returns all items which have the highest score in the
/// (2 * radius + 1) square block centred on them. Ties are resolved lexicographically.
pub fn local_maxima<T>(ts: &[T], radius: u32) -> Vec<T>
where
    T: Position + Score + Copy,
{
    let mut ordered_ts = ts.to_vec();
    ordered_ts.sort_by_key(|&c| (c.y(), c.x()));
    let height = match ordered_ts.last() {
        Some(t) => t.y(),
        None => 0,
    };

    let mut ts_by_row = vec![vec![]; (height + 1) as usize];
    for t in &ordered_ts {
        ts_by_row[t.y() as usize].push(t);
    }

    let mut max_ts = vec![];
    for t in &ordered_ts {
        let cx = t.x();
        let cy = t.y();
        let cs = t.score();

        let mut is_max = true;
        let row_lower = cy.saturating_sub(radius);
        let row_upper = if cy + radius + 1 > height {
            height
        } else {
            cy + radius + 1
        };
        for y in row_lower..row_upper {
            for c in &ts_by_row[y as usize] {
                if c.x() + radius < cx {
                    continue;
                }
                if c.x() > cx + radius {
                    break;
                }
                if c.score() > cs {
                    is_max = false;
                    break;
                }
                if c.score() < cs {
                    continue;
                }
                // Break tiebreaks lexicographically
                if (c.y(), c.x()) < (cy, cx) {
                    is_max = false;
                    break;
                }
            }
            if !is_max {
                break;
            }
        }

        if is_max {
            max_ts.push(*t);
        }
    }

    max_ts
}

            
           
                                                    
                                                     
                                                          
                 

                                            
                         
               
               
                   
     

            
                                                            
                             
         
     

                         
                            
                  
         
                            
                  
         
     

                      
                                
                      
         
     

           
                            
                      
                                  
                               
                                
                               
                                    
                                
                                
                       
                                  
                                  
                                  
          

                            
                                
                                
                                  
          

                                       
                                  
     

           
                                    
                                               
                              
                                           
                                            
                                           
                                
                                            
                                            
                   
                                              
                                              
                                              

                                                  
                                               
                                               
                                                 

                                                     
                                            
     

           
                                                                           
                                                                      
                                                                         
                                         
                                                
                                         
                                                
                                                                  
                                
                                
     

                                                                          
                                                      
                                                                                         
         
                                         
                           
     
                                                 
                                                
                                            

                                    
                                    
                                  

                                                                           
                                                       
                            
                               
                                                         
                                      

                                                              
                                                                        
                                                              
                                                                       

                                            
                                                
                                                                         
                                                                       
                                                                                             
                                                                                                
                                           
                                  
                         
                     
                 

                            
                                                           
                 
             
         

           
     

           
                    
                                                                           
                                                                        
                   
                                                       
                             
          
     
 

                 
            
               
                                    
                                                     
                                               
                    
                             

               
               
                                                                                                                           
                                                                     
                                                         

                                         
         
     
 

                 
            
             
                                                              
                                  
                                         
                                 
                      

            
                                                  
                            
                        
                            
                                         
                                                    
             
         
                                         
     

            
                                                   
                            
                        
                            
                                                       
             
         
                                         
     

            
                                                                        
                                                                               
                                  
                                                                       
                                                 
     

            
                                                                        
                          
                           
                                                        
                                                      
           
                                                 
     

            
                                                            
                                                        
                                                       
                                                 
     

            
                                                            
                                                        
                                                       
                                                 
     

            
                                                            
                                                        
                                                       
                                                 
     
 
