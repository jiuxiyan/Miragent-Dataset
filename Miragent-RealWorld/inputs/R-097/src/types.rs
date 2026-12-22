                                                                      
                                                                      
                                                           

                            

use core::marker::PhantomData;

use typenum::*;

              

                                                
   
                                                                               
                          
pub trait ChunkLength<A>: Unsigned {
                                                                               
    type SizedType;
}

impl<A> ChunkLength<A> for UTerm {
    type SizedType = ();
}

              
#[allow(dead_code)]
pub struct SizeEven<A, B> {
    parent1: B,
    parent2: B,
    _marker: PhantomData<A>,
}

              
#[allow(dead_code)]
pub struct SizeOdd<A, B> {
    parent1: B,
    parent2: B,
    data: A,
}

impl<A, N> ChunkLength<A> for UInt<N, B0>
where
    N: ChunkLength<A>,
{
    type SizedType = SizeEven<A, N::SizedType>;
}

impl<A, N> ChunkLength<A> for UInt<N, B1>
where
    N: ChunkLength<A>,
{
    type SizedType = SizeOdd<A, N::SizedType>;
}
