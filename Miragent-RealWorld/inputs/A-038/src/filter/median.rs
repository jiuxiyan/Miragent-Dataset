use crate::definitions::Image;
use image::{GenericImageView, Pixel};
use std::cmp::{max, min};

/// Applies a median filter of given dimensions to an image. Each output pixel is the median
/// of the pixels in a `(2 * x_radius + 1) * (2 * y_radius + 1)` kernel of pixels in the input image.
///
/// Pads by continuity. Performs O(max(x_radius, y_radius)) operations per pixel.
///
/// # Examples
       
                         
                  
                             
                 
                                         
   
                            
                    
                    
                   
      
   
                                                         
                                                    
      
                                  
                             
                                  
      
                                  
      
                                  
                             
                                  
   
                               
                  
                  
                 
      
   
                                                             
       
       
///
       
                         
                  
                             
                 
                                         
   
                                                
                                                         
                                                        
                                                              
                                                 
      
                                                                
                                       
   
                           
                                                         
                                                         
                                                        
      
   
                              
                                                 
                                                 
                                                
      
   
                                                             
       
       
///
       
                         
                  
                             
                 
                                         
   
                                                         
                                                                
   
                            
                      
                           
                        
                           
                          
      
   
                               
                      
                       
                          
                           
                          
      
   
                                                             
       
       
#[must_use = "the function does not modify the original image"]
pub fn median_filter<P>(image: &Image<P>, x_radius: u32, y_radius: u32) -> Image<P>
where
    P: Pixel<Subpixel = u8>,
{
    let (width, height) = image.dimensions();

    // Safety note: we rely on image dimensions being non-zero for uncheched indexing to be in bounds
    if width == 0 || height == 0 {
        return image.clone();
    }

    // Safety note: we perform unchecked indexing in several places after checking at type i32 that a coordinate is in bounds
    if (width + x_radius) > i32::MAX as u32 || (height + y_radius) > i32::MAX as u32 {
        panic!("(width + x_radius) and (height + y_radius) must both be <= i32::MAX");
    }

    let mut out = Image::<P>::new(width, height);
    let mut hist = initialise_histogram_for_top_left_pixel(image, x_radius, y_radius);
    slide_down_column(&mut hist, image, &mut out, 0, x_radius, y_radius);

    for x in 1..width {
        if x % 2 == 0 {
            slide_right(&mut hist, image, x, 0, x_radius, y_radius);
            slide_down_column(&mut hist, image, &mut out, x, x_radius, y_radius);
        } else {
            slide_right(&mut hist, image, x, height - 1, x_radius, y_radius);
            slide_up_column(&mut hist, image, &mut out, x, x_radius, y_radius);
        }
    }
    out
}

fn initialise_histogram_for_top_left_pixel<P>(
    image: &Image<P>,
    x_radius: u32,
    y_radius: u32,
) -> HistSet
where
    P: Pixel<Subpixel = u8>,
{
    let (width, height) = image.dimensions();

    let kernel_size = (2 * x_radius + 1) * (2 * y_radius + 1);
    let num_channels = P::CHANNEL_COUNT;

    let mut hist = HistSet::new(num_channels, kernel_size);
    let rx = x_radius as i32;
    let ry = y_radius as i32;

    for dy in -ry..(ry + 1) {
        // Safety note: 0 <= py <= height - 1
        let py = min(max(0, dy), height as i32 - 1) as u32;

        for dx in -rx..(rx + 1) {
            // Safety note: 0 <= px <= width - 1
            let px = min(max(0, dx), width as i32 - 1) as u32;

            // Safety: px and py are in bounds as explained in the 'Safety note' comments above
            unsafe {
                hist.incr(image, px, py);
            }
        }
    }

    hist
}

fn slide_right<P>(hist: &mut HistSet, image: &Image<P>, x: u32, y: u32, rx: u32, ry: u32)
where
    P: Pixel<Subpixel = u8>,
{
    let (width, height) = image.dimensions();

    // Safety note: unchecked indexing below relies on x and y being in bounds
    assert!(x < width);
    assert!(y < height);

    // Safety note: rx and ry are both >= 0 by construction
    let rx = rx as i32;
    let ry = ry as i32;

    // Safety note: 0 <= prev_x < width - rx - 1 < width
    let prev_x = max(0, x as i32 - rx - 1) as u32;
    // Safety note: 0 <= x + rx <= next_x <= width - 1
    let next_x = min(x as i32 + rx, width as i32 - 1) as u32;

    for dy in -ry..(ry + 1) {
        // Safety note: 0 <= py <= height - 1
        let py = min(max(0, y as i32 + dy), (height - 1) as i32) as u32;

        // Safety: prev_x and py are in bounds based on the 'Safety note' comments above
        unsafe {
            hist.decr(image, prev_x, py);
        }
        // Safety: next_x and py are in bounds based on the 'Safety note' comments above
        unsafe {
            hist.incr(image, next_x, py);
        }
    }
}

fn slide_down_column<P>(
    hist: &mut HistSet,
    image: &Image<P>,
    out: &mut Image<P>,
    x: u32,
    rx: u32,
    ry: u32,
) where
    P: Pixel<Subpixel = u8>,
{
    let (width, height) = image.dimensions();

    // Safety note: unchecked indexing below relies on x being in bounds
    assert!(x < width);

    // Safety note: rx and ry are both >= 0 by construction
    let rx = rx as i32;
    let ry = ry as i32;

    // Safety: hist.data.len() == P::CHANNEL_COUNT by construction
    unsafe {
        hist.set_to_median(out, x, 0);
    }

    for y in 1..height {
        // Safety note: 0 <= prev_y < height - ry - 1 < height
        let prev_y = max(0, y as i32 - ry - 1) as u32;
        // Safety note: 0 < 1 + ry <= next_y < height
        let next_y = min(y as i32 + ry, height as i32 - 1) as u32;

        for dx in -rx..(rx + 1) {
            // Safety note: 0 <= px < width
            let px = min(max(0, x as i32 + dx), (width - 1) as i32) as u32;

            // Safety: px and prev_y are in bounds based on the 'Safety note' comments above
            unsafe {
                hist.decr(image, px, prev_y);
            }

            // Safety: px and next_y are in bounds based on the 'Safety note' comments above
            unsafe {
                hist.incr(image, px, next_y);
            }
        }

        // Safety: hist.data.len() == P::CHANNEL_COUNT by construction
        unsafe {
            hist.set_to_median(out, x, y);
        }
    }
}

fn slide_up_column<P>(
    hist: &mut HistSet,
    image: &Image<P>,
    out: &mut Image<P>,
    x: u32,
    rx: u32,
    ry: u32,
) where
    P: Pixel<Subpixel = u8>,
{
    let (width, height) = image.dimensions();

    // Safety note: unchecked indexing below relies on x being in bounds
    assert!(x < width);

    // Safety note: rx and ry are both >= 0 by construction
    let rx = rx as i32;
    let ry = ry as i32;

    // Safety: hist.data.len() == P::CHANNEL_COUNT by construction
    unsafe {
        hist.set_to_median(out, x, height - 1);
    }

    for y in (0..(height - 1)).rev() {
        // Safety note: 0 < ry + 1 <= prev_y <= height - 1
        let prev_y = min(y as i32 + ry + 1, height as i32 - 1) as u32;
        // Safety note: 0 <= next_y < height - 1 - ry < height
        let next_y = max(0, y as i32 - ry) as u32;

        for dx in -rx..(rx + 1) {
            // Safety note: 0 <= px <= width - 1
            let px = min(max(0, x as i32 + dx), (width - 1) as i32) as u32;

            // Safety: px and prev_y are in bounds based on the 'Safety note' comments above
            unsafe {
                hist.decr(image, px, prev_y);
            }
            // Safety: px and next_y are in bounds based on the 'Safety note' comments above
            unsafe {
                hist.incr(image, px, next_y);
            }
        }

        // Safety: hist.data.len() == P::CHANNEL_COUNT by construction
        unsafe {
            hist.set_to_median(out, x, y);
        }
    }
}

// A collection of 256-slot histograms, one per image channel.
// Used to implement median_filter.
struct HistSet {
    // One histogram per image channel.
    data: Vec<[u32; 256]>,
    // Calls to `median` will only return the correct answer
    // if there are `expected_count` entries in the relevant
    // histogram in `data`.
    expected_count: u32,
}

impl HistSet {
    fn new(num_channels: u8, expected_count: u32) -> HistSet {
        HistSet {
            data: vec![[0u32; 256]; num_channels.into()],
            expected_count,
        }
    }

    /// Safety: requires x and y to be within image bounds and P::CHANNEL_COUNT <= self.data.len()
    unsafe fn incr<P>(&mut self, image: &Image<P>, x: u32, y: u32)
    where
        P: Pixel<Subpixel = u8>,
    {
        unsafe {
            let pixel = image.unsafe_get_pixel(x, y);
            let channels = pixel.channels();
            for c in 0..channels.len() {
                let p = *channels.get_unchecked(c) as usize;
                let hist = self.data.get_unchecked_mut(c);
                *hist.get_unchecked_mut(p) += 1;
            }
        }
    }

    /// Safety: requires x and y to be within image bounds and P::CHANNEL_COUNT <= self.data.len()
    unsafe fn decr<P>(&mut self, image: &Image<P>, x: u32, y: u32)
    where
        P: Pixel<Subpixel = u8>,
    {
        unsafe {
            let pixel = image.unsafe_get_pixel(x, y);
            let channels = pixel.channels();
            for c in 0..channels.len() {
                let p = *channels.get_unchecked(c) as usize;
                let hist = self.data.get_unchecked_mut(c);
                *hist.get_unchecked_mut(p) -= 1;
            }
        }
    }

    /// Safety: requires P::CHANNEL_COUNT <= self.data.len()
    unsafe fn set_to_median<P>(&self, image: &mut Image<P>, x: u32, y: u32)
    where
        P: Pixel<Subpixel = u8>,
    {
        unsafe {
            let target = image.get_pixel_mut(x, y);
            let channels = target.channels_mut();
            for c in 0..channels.len() {
                *channels.get_unchecked_mut(c) = self.channel_median(c as u8);
            }
        }
    }

    /// Safety: requires c < self.data.len()
    unsafe fn channel_median(&self, c: u8) -> u8 {
        unsafe {
            let hist = self.data.get_unchecked(c as usize);
            let mut count = 0;
            for i in 0..256 {
                count += *hist.get_unchecked(i);
                if 2 * count >= self.expected_count {
                    return i as u8;
                }
            }
            255
        }
    }
}

                 
            
             
                 
                                       
                                   

                                      
                                                                                 
                    
                                       
                                                     
                           
                                                                   
                                        
                  
             
          
     

                                                                                          
                                                                                          
                                                                                          

                                      
                                                                                               
                                                                                               
                                                                                               
                                                                                               
 

                 
            
               
                 
                                               
                                 
                             
                             

                                                                                       
                                           
                                                                                              
                                                 

                                      
                                 
         

                                                    
                                                        
                                                        
                                                                     

                                 
                                 

                            
                               
                                

                                         
                                             
                                                                                       
                                                                                        

                                                                    

                                 
                     
                 

                                 

                                           
                                               
             
         

           
     

                                    
                                   
                   
     

               
               
                                                                                                                                                                
                                                                               
                                                                   

                                         
         
     
 
