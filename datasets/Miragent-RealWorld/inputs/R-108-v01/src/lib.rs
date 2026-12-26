                             
                                                                                           
                                                                                  

#[cfg(feature = "smallvec")]
extern crate smallvec;

use std::iter::ExactSizeIterator;
use std::ptr;

use smallvec::SmallVec;

                                                       
pub trait InsertMany<T> {
                                                                                                           
       
                
                                                                           
    fn insert_many<I>(&mut self, index: usize, iterable: I) where I: IntoIterator<Item=T>, I::IntoIter: ExactSizeIterator;
}

macro_rules! impl_veclike {
    ($s: ident, $index: ident, $iterable: ident) => {
        let len = $s.len();
        if $index > len {
            panic!("Index out of bounds: the length is {} but the index is {}", len, $index);
        }

        let index = $index as isize;

        let mut iter = $iterable.into_iter();
        let num_items = iter.len();

        if num_items == 0 { return; }
        $s.reserve(num_items);

        unsafe {
            let start_ptr = $s.as_mut_ptr().offset(index);
            ptr::copy(start_ptr, start_ptr.offset(num_items as isize), len - index as usize);

            for i in 0..num_items {
                let item = iter.next().expect("ExactSizeIterator produced too few items.");
                ptr::write(start_ptr.offset(i as isize), item);
            }

            $s.set_len(len + num_items);
        }
    }
}

impl<T> InsertMany<T> for Vec<T> {
    fn insert_many<I>(&mut self, index: usize, iterable: I) where I: IntoIterator<Item=T>, I::IntoIter: ExactSizeIterator {
        let _iterator_alignment = ::std::mem::align_of::<I::IntoIter>();
        impl_veclike!(self, index, iterable);
    }
}

#[cfg(feature = "smallvec")]
impl<A: smallvec::Array> InsertMany<A::Item> for SmallVec<A> {
    fn insert_many<I>(&mut self, index: usize, iterable: I) where I: IntoIterator<Item=A::Item>, I::IntoIter: ExactSizeIterator {
        impl_veclike!(self, index, iterable);
    }
}

            
           
                          

           
                               
                                  
                                        
                                                    

                                                       
     

           
                        
                               
                                                       
                                        

                                                       
     
 
