                                                                                                    
              
   
                                                                                             
                                              
   
                
       
                   
                             
                                                    
                                
                                                    
               
                        
                                                                             
   
                                                                                     
                                                            
       
   
                                            
             
                                                                 
       
   
                                                                                                       
                                                                                                
                                                                                                   
                                                                                                                
                                                        
   
#![feature(const_generics)]
mod zeroable;

use std::alloc::{alloc, alloc_zeroed, dealloc, Layout};
use std::ops::{Index, IndexMut, Range};

use crate::zeroable::Zeroable;

pub struct Array<T> {
    size: usize,
    ptr: *mut T,
}

unsafe impl<T> Sync for Array<T>{}
unsafe impl<T> Send for Array<T>{}

impl<T> Array<T> {
                                                            
    pub fn iter<'a>(&'a self) -> ArrayIter<'a, T> {
        ArrayIter{
            arr: &self,
            iter: 0usize
        }
    }

                        
    pub fn to_slice<'a>(&'a self) -> &'a [T] {
        unsafe { std::slice::from_raw_parts(self.ptr as *const T, self.size) }
    }

                                
    pub fn to_slice_mut<'a>(&'a mut self) -> &'a mut [T] {
        unsafe { std::slice::from_raw_parts_mut(self.ptr, self.size) }
    }

                                                            
                 

                                                      
    pub fn len(&self) -> usize {
        self.size
    }
}

impl<T> Array<T>
  where T: Zeroable {
                                                                                                   
                                                                                                 
                                                                                      
    pub fn zero(size: usize) -> Self {
        let objsize = std::mem::size_of::<T>();
        let layout = Layout::from_size_align(size * objsize, 8).unwrap();
        let ptr = unsafe {
            alloc_zeroed(layout) as *mut T
        };
        Self{size, ptr}
    }
}

impl<T> Array<T>
  where T: Default + Copy {
                                                                             
    pub fn new(size: usize) -> Self {
        let objsize = std::mem::size_of::<T>();
        let layout = Layout::from_size_align(size * objsize, 8).unwrap();
        let ptr = unsafe {
            alloc(layout) as *mut T
        };
        let default: T = Default::default();
        for i in 0..size {
            unsafe {
                (*(ptr.wrapping_offset(i as isize))) = default;
            }
        }
        Self{size, ptr}
    }
}

impl<T> Array<T>
  where T: Clone {
                                                                                         
    pub fn new_from_template(size: usize, template: &T) -> Self {
        let objsize = std::mem::size_of::<T>();
        let layout = Layout::from_size_align(size * objsize, 8).unwrap();
        let ptr = unsafe {
            alloc(layout) as *mut T
        };
        {
            let mut positions = 0..size;
            while let Some(i) = positions.next() {
            unsafe {
                (*(ptr.wrapping_offset(i as isize))) = template.clone();
            }
        }
        }
        Self{size, ptr}
    }
}

impl<T> Index<usize> for Array<T> {
    type Output = T;

    fn index<'a>(&'a self, idx: usize) -> &'a Self::Output {

        unsafe {
            self.ptr.wrapping_offset(idx as isize).as_ref()
        }.unwrap()
    }
}

impl<T> IndexMut<usize> for Array<T> {

    fn index_mut<'a>(&'a mut self, idx: usize) -> &'a mut Self::Output {

        unsafe {
            self.ptr.wrapping_offset(idx as isize).as_mut()
        }.unwrap()
    }
}

impl<T> Index<Range<usize>> for Array<T> {
    type Output = [T];

    fn index<'a>(&'a self, idx: Range<usize>) -> &'a Self::Output {
        &self.to_slice()[idx]
    }
}

impl<T> IndexMut<Range<usize>> for Array<T> {

    fn index_mut<'a>(&'a mut self, idx: Range<usize>) -> &'a mut Self::Output {
        &mut self.to_slice_mut()[idx]
    }
}

impl<T> Drop for Array<T> {

    fn drop(&mut self) {
        let objsize = std::mem::size_of::<T>();
        let layout = Layout::from_size_align(self.size * objsize, 8).unwrap();
        unsafe {
            dealloc(self.ptr as *mut u8, layout);
        }
    }
}

impl<'a, T> IntoIterator for &'a Array<T> {
    type Item = &'a T;
    type IntoIter = ArrayIter<'a, T>;
                                                                
                  
           
                       
                                              
                       
                              
         
           
    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

pub struct ArrayIter<'a, T> {
    arr: &'a Array<T>,
    iter: usize
}

impl<'a, T> Iterator for ArrayIter<'a, T> {
    type Item = &'a T;

    fn next(&mut self) -> Option<Self::Item> {
        match self.iter < self.arr.len() {
            true => {
                self.iter += 1;
                Some(&self.arr[self.iter - 1])
            },
            false => None
        }
    }
}

impl<'a, T> ExactSizeIterator for ArrayIter<'a, T> {

    fn len(&self) -> usize {
        self.arr.size - self.iter
    }
}

            
          
                    
                                
                 

           
                       
                                                                                            
                                          
     

           
                        
                                   
                                                
                                                                 
                                                                               
                                       
     

                    
                      
               
              
     

           
                         
                                                        
                                                                                     
                                 
                                 
                                 
                                 
     

           
                      
                                           
                                                          
                                       
     

           
                     
                                               

                                         
                                  
           

                           
     

           
                         
                                                                                 
         
                                                  
                       
         
                               
                                         
                                                   
                                  
                       
           
                            
                                                  
     

           
                    
                                                                
                        
                             
                     
         
                           
     

           
                         
                                                                    
                                           
                                                  
                              
     

           
                     
                                                
                        
                              
                     
         
                           
     

           
                         
                                                    
                                   
                        
                   
         
                              
     
 
