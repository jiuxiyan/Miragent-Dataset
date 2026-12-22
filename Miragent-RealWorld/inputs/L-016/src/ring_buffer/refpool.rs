use core::mem::MaybeUninit;

use ::refpool::{PoolClone, PoolDefault};

use crate::ring_buffer::index::RawIndex;
use crate::types::ChunkLength;
use crate::RingBuffer;

impl<A, N> PoolDefault for RingBuffer<A, N>
where
    N: ChunkLength<A>,
{
    unsafe fn default_uninit(target: &mut MaybeUninit<Self>) {
        let ptr = target.as_mut_ptr();
        let origin_ptr: *mut RawIndex<N> = &mut (*ptr).origin;
        let length_ptr: *mut usize = &mut (*ptr).length;
        origin_ptr.write(0.into());
        length_ptr.write(0);
    }
}

impl<A, N> PoolClone for RingBuffer<A, N>
where
    A: Clone,
    N: ChunkLength<A>,
{
    unsafe fn clone_uninit(&self, target: &mut MaybeUninit<Self>) {
        let ptr = target.as_mut_ptr();
        let origin_ptr: *mut RawIndex<N> = &mut (*ptr).origin;
        let length_ptr: *mut usize = &mut (*ptr).length;
        let data_ptr: *mut _ = &mut (*ptr).data;
        let data_ptr: *mut A = (*data_ptr).as_mut_ptr().cast();
        origin_ptr.write(self.origin);
        length_ptr.write(self.length);
        for index in self.range() {
            data_ptr
                .add(index.to_usize())
                .write((*self.ptr(index)).clone());
        }
    }
}

            
          
                 
                                   
                                

           
                            
                                                          
                                               
         
                                                            
                               
                               
                               
         
                                                 
                                                                             
                                                                 
                                                                 
                                                                 
                               
                               
                               
                                                
     
 
