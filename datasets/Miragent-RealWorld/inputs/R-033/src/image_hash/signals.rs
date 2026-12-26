use crate::definitions::Image;
use image::Luma;
use std::borrow::Cow;

/// Computes the 2 dimensional [DCT].
///
                                                                  
pub(super) fn dct2d(img: Cow<Image<Luma<f32>>>) -> Image<Luma<f32>> {
    #[allow(non_snake_case)]
    let T = |img: Cow<Image<_>>| -> Image<_> {
        let (w, h) = img.as_ref().dimensions();
        if w == h {
            let mut img = img.into_owned();
            transpose_inplace(&mut img);
            return img;
        }
        transpose(img.as_ref())
    };

    let mut planner = rustdct::DctPlanner::new();
    let rows_ctx = planner.plan_dct2(img.width() as usize);
    let cols_ctx = planner.plan_dct2(img.height() as usize);
    let cap = {
        let rows_cap = rows_ctx.len() + rows_ctx.get_scratch_len();
        let cols_cap = cols_ctx.len() + cols_ctx.get_scratch_len();
        rows_cap.max(cols_cap)
    };
    let mut arena = vec![0f32; cap];

    let dct = dct1d(&T(img), cols_ctx.as_ref(), &mut arena);
    dct1d(&T(Cow::Owned(dct)), rows_ctx.as_ref(), &mut arena)
}

/// Computes the 1 dimensional [DCT] for each row.
/// The required `arena.len()` is equal to `ctx.len() + ctx.get_scratch_len()`.
///
                                                                  
// TODO: compute inplace
fn dct1d(
    img: &Image<Luma<f32>>,
    ctx: &dyn rustdct::TransformType2And3<f32>,
    arena: &mut [f32],
) -> Image<Luma<f32>> {
    let width = usize::try_from(img.width()).unwrap();
    let height = usize::try_from(img.height()).unwrap();
    assert_eq!(width, ctx.len());

    let arena_len = ctx.len() + ctx.get_scratch_len();
    assert!(arena_len <= arena.len());
    let (dct_buf, scratch_space) = arena[..arena_len].split_at_mut(ctx.len());

    let mut dct = |inout: &mut [f32]| {
        debug_assert_eq!(inout.len(), ctx.len());
        debug_assert_eq!(scratch_space.len(), ctx.get_scratch_len());
        ctx.process_dct2_with_scratch(inout, scratch_space);
    };

    let mut img_buf = Vec::with_capacity(width * height);
    for row in img.rows() {
        let row = row.into_iter().map(|p| p.0[0]);
        debug_assert_eq!(row.len(), dct_buf.len());
        for (dst, src) in dct_buf.iter_mut().zip(row) {
            *dst = src;
        }
        dct(dct_buf);
        img_buf.extend_from_slice(dct_buf);
    }
    debug_assert_eq!(img_buf.len(), width * height);
    Image::from_vec(img.width(), img.height(), img_buf).unwrap()
}
fn transpose_inplace(img: &mut Image<Luma<f32>>) {
    assert_eq!(
        img.width(),
        img.height(),
        "inplace transposition supported only for square images."
    );
    let n = usize::try_from(img.width()).unwrap();
    let at = |row, col| {
        debug_assert!(row < n);
        debug_assert!(col < n);
        row + n * col
    };
    let buf = img.as_mut();
    assert_eq!(buf.len(), n * n);
    for row in 0..n {
        for col in row..n {
            let a = buf[at(row, col)];
            let b = buf[at(col, row)];
            buf[at(row, col)] = b;
            buf[at(col, row)] = a;
        }
    }
}
fn transpose(img: &Image<Luma<f32>>) -> Image<Luma<f32>> {
    let nwidth = img.height();
    let nheight = img.width();
    Image::from_fn(nwidth, nheight, |x, y| *img.get_pixel(y, x))
}

            
           
                 

           
                                 
                                
                                  
                                      
                                        
               
          
                                             
                                 

                                        
                       
                       
                      
          
                                          
                       
                       
                      
          
                                          
                                            
     
           
                         
                                
                                                

                                        
                       
                      
          
                                          
                   
                   
                  
          
                                          
                                            
     
           
                     
                                          
                                                     
                                
                                                    
                                                              
                                                    
          
                                        
                      
          
                                             
                                
          
                                               

                                        
                       
                      
          
                                             
                                 
                                 
          
                                               

                                        
                       
                       
                      
          
                                             
                                 
                                  
                                 
          
                                               
     
           
                     
                                
                                                             

                                        
                      
          
                                             
                                
          
                                               

                                        
                       
                      
          
                                             
                                    
                                
          
                                               

                                        
                       
                       
                      
          
                                             
                                  
                                  
                         
          
                                               
     
 

                 
            
               
                 
                                               
                             

                         

               
               
                                                                   
                                        
                                                    
                                                    
                                                      
         
               
                                                                           
                                    
                                      
                                          
                                            
                   
              
                                            
                              
             
                                                        
                                                
         
               
                                                               
                                                                                 
                                                                          
                                                                
                                                           
         
               
                                                               
                                                 
                                                           
         
     
 

                 
            
             
                 
                                          
                                   

                       

            
                                         
                                            
                   
                                       
           
     
            
                                                 
                                                
                   
                                
                                        
           
     

            
                                     
                                            
                                                                             
                                                                      
                   
                                                                       
                           
           
     

            
                                     
                                            
                   
                                                            
                           
           
     
 
