//! # partial_sort
//!
                                                                                                                                                                           
                                                                                              
                                                                                                  
                                                                                                   
                                                                                
//!
//!
                                                                                                                 
//!
           
                  
                          
       
//!
//!
//! # Example
       
                                    
   
                                               
                                         
                          
       

#![crate_type = "lib"]
#![crate_name = "partial_sort"]
#![cfg_attr(feature = "nightly", feature(test))]

use std::cmp::Ordering;
use std::cmp::Ordering::Less;
use std::{mem, ptr};

pub trait PartialSort {
    type Item;

    fn partial_sort<F>(&mut self, _: usize, _: F)
    where
        F: FnMut(&Self::Item, &Self::Item) -> Ordering;
}

impl<T> PartialSort for [T] {
    type Item = T;

    fn partial_sort<F>(&mut self, last: usize, mut cmp: F)
    where
        F: FnMut(&Self::Item, &Self::Item) -> Ordering,
    {
        partial_sort(self, last, |a, b| cmp(a, b) == Less);
    }
}

pub fn partial_sort<T, F>(v: &mut [T], last: usize, mut is_less: F)
where
    F: FnMut(&T, &T) -> bool,
{
    debug_assert!(last <= v.len());

    make_heap(v, last, &mut is_less);

    unsafe {
        for i in last..v.len() {
            if is_less(v.get_unchecked(i), v.get_unchecked(0)) {
                v.swap(0, i);
                adjust_heap(v, 0, last, &mut is_less);
            }
        }

        sort_heap(v, last, &mut is_less);
    }
}

#[inline]
fn make_heap<T, F>(v: &mut [T], last: usize, is_less: &mut F)
where
    F: FnMut(&T, &T) -> bool,
{
    match last < 2 {
        true => {
            return;
        },
        false => (),
    }

    let len = last;
    let left_operand = (len - 2);
    let mut parent = left_operand / 2;

    loop {
        adjust_heap(v, parent, len, is_less);
        if parent == 0 {
            return;
        }
        parent -= 1;
    }
}

/// adjust_heap is a shift up adjust op for the heap
#[inline]
fn adjust_heap<T, F>(v: &mut [T], hole_index: usize, len: usize, is_less: &mut F)
where
    F: FnMut(&T, &T) -> bool,
{
    let mut left_child = hole_index * 2 + 1;

    unsafe {
        // All methods were benchmarked, and the 3rd showed best results. So we chose that one.
        let mut tmp = mem::ManuallyDrop::new(ptr::read(&v[hole_index]));
        let mut hole = InsertionHole {
            src: &mut *tmp,
            dest: &mut v[hole_index],
        };

        while left_child < len {
            if left_child + 1 < len
                && is_less(v.get_unchecked(left_child), v.get_unchecked(left_child + 1))
            {
                left_child += 1;
            }

            if is_less(&*tmp, v.get_unchecked(left_child)) {
                ptr::copy_nonoverlapping(&v[left_child], hole.dest, 1);
                hole.dest = &mut v[left_child];
            } else {
                break;
            }

            left_child = left_child * 2 + 1;
        }
    }

    // COPY From std::sort_by
    // When dropped, copies from `src` into `dest`.
    struct InsertionHole<T> {
        src: *mut T,
        dest: *mut T,
    }

    impl<T> Drop for InsertionHole<T> {
        fn drop(&mut self) {
            unsafe {
                ptr::copy_nonoverlapping(self.src, self.dest, 1);
            }
        }
    }
}

#[inline]
unsafe fn sort_heap<T, F>(v: &mut [T], last: usize, is_less: &mut F)
where
    F: FnMut(&T, &T) -> bool,
{
    let mut last = last;
    while last > 1 {
        v.swap(0, last - 1);
        adjust_heap(v, 0, last - 1, is_less);
        last -= 1;
    }
}

            
           
                           
                 
                       
                    

           
                     
                                                                
                                                
     

           
                      
                                                                
                     
                                   
                 

                                                   
                                                             
     

           
                              
                                         
                                                                             
          
                     
                                   
                 

                                                   
                                                             
     

           
                          
                                                
                                    
         

                         
                        
         

                                  
                                     
                                 
             
         
                                      
                                                                  
                                                      
                      
             
         

                         
                        
         

                                  
                                     
                                 
             
         
                                      
                                                                  
                                                      
                      
             
         

                                        

                                                                                           
                                                                  
                                           
         

                                                    
                                                     
                                                    
                                                     
                                                     
                                                    
                                                    
                                                    
                                                     
          

                     
                                   
                                                                

                                                                                

                                                               
                                 
                                               
           
     

              
                                    
                              
                                                
      
                                     
                                                                       
      
                                                                                           
                                        
                        
      
                                                                
                                                                                  
            
        
 

                           
            
             
                      

                      

                                         

                                                         

                           
                                     

                                
                                 

                           
                                         
                                              
                                                                    
     

            
                                          
                           

                   
                                                        
                           
           
     

            
                                            
                           

                   
                                                        
                                                      
           
     

            
                                             
                           

                   
                                                        
                                                       
           
     

            
                                              
                           

                   
                                                        
                                                        
           
     

            
                                               
                           

                   
                                                        
                                                         
           
     

            
                                      
                           

                   
                                                    
                                              
                                
           
     
 
