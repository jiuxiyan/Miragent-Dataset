use core::mem::MaybeUninit;

use ::refpool::{PoolClone, PoolDefault};

use crate::Chunk;

impl<A, const N: usize> PoolDefault for Chunk<A, N> {
    unsafe fn default_uninit(target: &mut MaybeUninit<Self>) {
        let ptr = target.as_mut_ptr();
        let left_ptr: *mut usize = &mut (*ptr).left;
        let right_ptr: *mut usize = &mut (*ptr).right;
        left_ptr.write(0);
        right_ptr.write(0);
    }
}

impl<A, const N: usize> PoolClone for Chunk<A, N>
where
    A: Clone,
{
    unsafe fn clone_uninit(&self, target: &mut MaybeUninit<Self>) {
        let ptr = target.as_mut_ptr();
        let left_ptr: *mut usize = &mut (*ptr).left;
        let right_ptr: *mut usize = &mut (*ptr).right;
        let data_ptr: *mut _ = &mut (*ptr).data;
        let data_ptr: *mut A = (*data_ptr).as_mut_ptr().cast();
        left_ptr.write(self.left);
        right_ptr.write(self.right);
        for index in self.left..self.right {
            data_ptr.add(index).write((*self.ptr(index)).clone());
        }
    }
}

            
          
                 
                                   
                                

           
                            
                                                         
                                               
         
                                                            
                               
                               
                               
         
                                                 
                                                                        
                                                                
                                                                
                                                                
                               
                               
                               
                                                
     
 
