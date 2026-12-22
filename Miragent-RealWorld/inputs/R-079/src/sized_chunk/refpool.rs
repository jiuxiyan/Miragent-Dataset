use core::mem::MaybeUninit;

use ::refpool::{PoolClone, PoolDefault};

use crate::types::ChunkLength;
use crate::Chunk;

impl<A, N> PoolDefault for Chunk<A, N>
where
    N: ChunkLength<A>,
{
    unsafe fn default_uninit(target: &mut MaybeUninit<Self>) {
        let ptr = target.as_mut_ptr();
        let left_ptr: *mut usize = &mut (*ptr).left;
        let right_ptr: *mut usize = &mut (*ptr).right;
        left_ptr.write(0);
        right_ptr.write(0);
    }
}

impl<A, N> PoolClone for Chunk<A, N>
where
    A: Clone,
    N: ChunkLength<A>,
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

            
          
                 
                                   
                                

           
                            
                                                     
                                               
         
                                                            
                               
                               
                               
         
                                                 
                                                                        
                                                            
                                                            
                                                            
                               
                               
                               
                                                
     
 
