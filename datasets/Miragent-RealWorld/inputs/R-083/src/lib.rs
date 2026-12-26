#![deny(missing_docs)]

                                                                                                        
                 
   
                                                                                                   
                                                                                                     
                                                                               
   
                                                                                                  
                                                                             
   
                                           
                                                                                       
                                       
                                                                    
   
                                              
                                                                                              
                                    
                                                                                                   
                                                                   
   
   
                       
   
                  
   
                                        
   
                                                     
   
   
               
   
                                                                                                 
                                                                                           
                                                                                          
                                                                              
   
                                                                                                   
                                                                                             
                                                         
   
                           
   
                                                                                          
                                               
   
                  
                
                                                      
                
                                                
       
   
                                       
   
           
                      
                   
   
                            
                                                 
                         
                                
         
     
   
                                                         
                                                     
                                                       
                         
     
   
                        
                                                    
                         
                         
     
   
                                        
      
                                                                                      
                                                   
                                           
     
       
   
                                                                
   
                                                                                                   
                                                                                                
                                                                                                 
                                                       
     
                                                                                                
                                                                                                 
                                                                                            
                                                                                               
                                    
     
                                                                                          
                                                                                               
                                                                                                
   
                                            
   
                                                                                                
                                                                                           
                                                                                               
                                                                                        
                                                                                                    
   
                                                                                                
                                                     
   
                                                                                                    
                                                                                                 
                                                                              
   
                                
   
                                                                                                
                               
   
                                                                                                    
                                                                                                  
                                                                                                
         
   
                   
   
                                    
   
                                                                                          
                                                                                               
                                                                                 
                                                                   
                                                                               
   
                                                                                         
                                                                                                
                                         
   
                                                                                                  
                                                                                            
             
   
                                                          

#![cfg_attr(not(feature = "std"), no_std)]
#![cfg_attr(feature = "unstable", feature(trusted_len))]
#![allow(clippy::comparison_chain, clippy::missing_safety_doc)]

extern crate alloc;

use alloc::alloc::*;
use alloc::{boxed::Box, vec::Vec};
use core::borrow::*;
use core::cmp::*;
use core::convert::TryFrom;
use core::convert::TryInto;
use core::hash::*;
use core::iter::FromIterator;
use core::marker::PhantomData;
use core::ops::Bound;
use core::ops::{Deref, DerefMut, RangeBounds};
use core::ptr::NonNull;
use core::slice::Iter;
use core::{fmt, mem, ops, ptr, slice};

use impl_details::*;

#[cfg(feature = "malloc_size_of")]
use malloc_size_of::{MallocShallowSizeOf, MallocSizeOf, MallocSizeOfOps};

                                                                     

#[cfg(not(feature = "gecko-ffi"))]
mod impl_details {
    pub type SizeType = usize;
    pub const MAX_CAP: usize = !0;

    #[inline(always)]
    pub fn assert_size(x: usize) -> SizeType {
        x
    }

    #[inline(always)]
    pub fn pack_capacity_and_auto(cap: SizeType, auto: bool) -> SizeType {
        debug_assert!(!auto);
        cap
    }

    #[inline(always)]
    pub fn unpack_capacity(cap: SizeType) -> usize {
        cap
    }

    #[inline(always)]
    pub fn is_auto(_: SizeType) -> bool {
        false
    }
}

#[cfg(feature = "gecko-ffi")]
mod impl_details {
                                                                    
      
                                                           
               
      
                                           
      
             
               
                          
                                
                                   
        
          
      
                                                                    
                                                                           
                                                                         
                                                                           
                                                     
      
                                                                       
                                                                         
                                                                                    
      
                                                                                   

    pub type SizeType = u32;

    pub const MAX_CAP: usize = i32::max_value() as usize;

                                  
    pub const AUTO_ARRAY_HEADER_OFFSET: usize = 8;

                                                                       
                                                                    
                                                                    
                                             
    #[cfg(target_endian = "little")]
    pub fn unpack_capacity(cap: SizeType) -> usize {
        (cap as usize) & !(1 << 31)
    }
    #[cfg(target_endian = "little")]
    pub fn is_auto(cap: SizeType) -> bool {
        (cap & (1 << 31)) != 0
    }
    #[cfg(target_endian = "little")]
    pub fn pack_capacity_and_auto(cap: SizeType, auto: bool) -> SizeType {
        cap | ((auto as SizeType) << 31)
    }

                                                                   
                                                                   
                                                                
    #[cfg(target_endian = "big")]
    pub fn unpack_capacity(cap: SizeType) -> usize {
        (cap >> 1) as usize
    }
    #[cfg(target_endian = "big")]
    pub fn is_auto(cap: SizeType) -> bool {
        (cap & 1) != 0
    }
    #[cfg(target_endian = "big")]
    pub fn pack_capacity_and_auto(cap: SizeType, auto: bool) -> SizeType {
        (cap << 1) | (auto as SizeType)
    }

    #[inline]
    pub fn assert_size(x: usize) -> SizeType {
        if x > MAX_CAP as usize {
            panic!("nsTArray size may not exceed the capacity of a 32-bit sized int");
        }
        x as SizeType
    }
}

#[cold]
fn capacity_overflow() -> ! {
    panic!("capacity overflow")
}

trait UnwrapCapOverflow<T> {
    fn unwrap_cap_overflow(self) -> T;
}

impl<T> UnwrapCapOverflow<T> for Option<T> {
    fn unwrap_cap_overflow(self) -> T {
        match self {
            Some(val) => val,
            None => capacity_overflow(),
        }
    }
}

impl<T, E> UnwrapCapOverflow<T> for Result<T, E> {
    fn unwrap_cap_overflow(self) -> T {
        match self {
            Ok(val) => val,
            Err(_) => capacity_overflow(),
        }
    }
}

                           
  
                                                                 
  
                                                                
                                                               
                                                              
                                                         
                                                              
                                                  
  
                                                              
                                                            
                                                   
                                                       
#[cfg_attr(all(feature = "gecko-ffi", any(test, miri)), repr(align(8)))]
#[repr(C)]
struct Header {
    _len: SizeType,
    _cap: SizeType,
}

impl Header {
    #[inline]
    #[allow(clippy::unnecessary_cast)]
    fn len(&self) -> usize {
        self._len as usize
    }

    #[inline]
    fn set_len(&mut self, len: usize) {
        self._len = assert_size(len);
    }

    fn cap(&self) -> usize {
        unpack_capacity(self._cap)
    }

    fn set_cap_and_auto(&mut self, cap: usize, is_auto: bool) {
                                                  
        debug_assert_eq!(
            unpack_capacity(pack_capacity_and_auto(cap as SizeType, is_auto)),
            cap
        );
        self._cap = pack_capacity_and_auto(assert_size(cap), is_auto);
    }

    #[inline]
    fn is_auto(&self) -> bool {
        is_auto(self._cap)
    }
}

                                               
                                                                       
                                                                             
                                                                              
                        
#[cfg(any(not(feature = "gecko-ffi"), test, miri))]
static EMPTY_HEADER: Header = Header { _len: 0, _cap: 0 };

#[cfg(all(feature = "gecko-ffi", not(test), not(miri)))]
extern "C" {
    #[link_name = "sEmptyTArrayHeader"]
    static EMPTY_HEADER: Header;
}

                                             

                                                                              
   
            
   
                                                             
fn alloc_size<T>(cap: usize) -> usize {
                                                   
      
                                                                                    
                                                           
    let header_size = mem::size_of::<Header>() as isize;
    let padding = padding::<T>() as isize;

    let data_size = if mem::size_of::<T>() == 0 {
                                                                                       
                                                                                   
        0
    } else {
        let cap: isize = cap.try_into().unwrap_cap_overflow();
        let elem_size = mem::size_of::<T>() as isize;
        elem_size.checked_mul(cap).unwrap_cap_overflow()
    };

    let final_size = data_size
        .checked_add(header_size + padding)
        .unwrap_cap_overflow();

                                                                                    
    final_size as usize
}

                                                              
fn padding<T>() -> usize {
    let alloc_align = alloc_align::<T>();
    let header_size = mem::size_of::<Header>();

    if alloc_align > header_size {
        if cfg!(feature = "gecko-ffi") {
            panic!(
                "nsTArray does not handle alignment above > {} correctly",
                header_size
            );
        }
        alloc_align - header_size
    } else {
        0
    }
}

                                                       
fn alloc_align<T>() -> usize {
    max(mem::align_of::<T>(), mem::align_of::<Header>())
}

                                                        
   
            
   
                                                       
fn layout<T>(cap: usize) -> Layout {
    unsafe { Layout::from_size_align_unchecked(alloc_size::<T>(cap), alloc_align::<T>()) }
}

                                                                              
   
            
   
                                                       
fn header_with_capacity<T>(cap: usize, is_auto: bool) -> NonNull<Header> {
    debug_assert!(cap > 0);
    unsafe {
        let layout = layout::<T>(cap);
        let header = alloc(layout) as *mut Header;

        if header.is_null() {
            handle_alloc_error(layout)
        }

        ptr::write(
            header,
            Header {
                _len: 0,
                _cap: if mem::size_of::<T>() == 0 {
                                                                
                    MAX_CAP as SizeType
                } else {
                    pack_capacity_and_auto(assert_size(cap), is_auto)
                },
            },
        );

        NonNull::new_unchecked(header)
    }
}

                                                                           
#[repr(C)]
pub struct ThinVec<T> {
    ptr: NonNull<Header>,
    boo: PhantomData<T>,
}

unsafe impl<T: Sync> Sync for ThinVec<T> {}
unsafe impl<T: Send> Send for ThinVec<T> {}

                                                 
   
                                                                           
                                                    
                                                     
                                       
   
               
                                   
                               
                            
                            
                            
   
                                
                                 
     
       
#[macro_export]
macro_rules! thin_vec {
    (@UNIT $($t:tt)*) => (());

    ($elem:expr; $n:expr) => ({
        let mut vec = $crate::ThinVec::new();
        vec.resize($n, $elem);
        vec
    });
    () => {$crate::ThinVec::new()};
    ($($x:expr),*) => ({
        let len = [$($crate::thin_vec!(@UNIT $x)),*].len();
        let mut vec = $crate::ThinVec::with_capacity(len);
        $(vec.push($x);)*
        vec
    });
    ($($x:expr,)*) => ($crate::thin_vec![$($x),*]);
}

impl<T> ThinVec<T> {
                                    
       
                               
    #[cfg(not(feature = "const_new"))]
    pub fn new() -> ThinVec<T> {
        ThinVec::with_capacity(0)
    }

                                    
       
                               
    #[cfg(feature = "const_new")]
    pub const fn new() -> ThinVec<T> {
        unsafe {
            ThinVec {
                ptr: NonNull::new_unchecked(&EMPTY_HEADER as *const Header as *mut Header),
                boo: PhantomData,
            }
        }
    }

                                                                                  
       
                                                                            
                                                                               
                                                                     
       
                                                                         
                                                                           
       
                                                                               
                                                              
       
                                                                                          
                                                                              
                                                                                
                                                                       
       
                                                               
                                   
       
                
       
                                                              
       
                  
       
           
                              
       
                                                 
       
                                                                             
                                 
                                      
       
                                                     
                        
                        
         
                                  
                                      
       
                                                     
                     
                                  
                                      
       
                                                                            
                                                        
                                                         
       
                                                       
                                                        
           
    pub fn with_capacity(cap: usize) -> ThinVec<T> {
                                                                       
                                                                          
                                                                          
                                                                           
                                                                          
                                                                      
                    
        let _ = padding::<T>();

        if cap == 0 {
            unsafe {
                ThinVec {
                    ptr: NonNull::new_unchecked(&EMPTY_HEADER as *const Header as *mut Header),
                    boo: PhantomData,
                }
            }
        } else {
            ThinVec {
                ptr: header_with_capacity::<T>(cap, false),
                boo: PhantomData,
            }
        }
    }

                            

    fn ptr(&self) -> *mut Header {
        self.ptr.as_ptr()
    }
    fn header(&self) -> &Header {
        unsafe { self.ptr.as_ref() }
    }
    fn data_raw(&self) -> *mut T {
                                                                       
                                                                        
                                                                         
                                                         
        let padding = padding::<T>();

                                                                         
                                                                          
                                                                      
                              
          
                                                                 
                                                                       
                                                                           
                                                               
        let empty_header_is_aligned = if cfg!(feature = "gecko-ffi") {
                                                                 
                                                                
                                                      
            true
        } else {
                                                                 
                                                                   
                                                                 
                                                                   
                                                              
                                       
            mem::align_of::<Header>() >= mem::align_of::<T>() && padding == 0
        };

        unsafe {
            if !empty_header_is_aligned && self.header().cap() == 0 {
                NonNull::dangling().as_ptr()
            } else {
                                                                         
                                                                     
                let header_size = mem::size_of::<Header>();
                let ptr = self.ptr.as_ptr() as *mut u8;
                ptr.add(header_size + padding) as *mut T
            }
        }
    }

                                                      
    unsafe fn header_mut(&mut self) -> &mut Header {
        &mut *self.ptr()
    }

                                                                      
                        
       
                  
       
           
                               
       
                                   
                               
           
    pub fn len(&self) -> usize {
        self.header().len()
    }

                                                          
       
                  
       
           
                              
       
                                   
                              
       
                  
                               
           
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

                                                                  
                     
       
                  
       
           
                              
       
                                                           
                                       
           
    pub fn capacity(&self) -> usize {
        self.header().cap()
    }

                                                                          
    pub fn has_capacity(&self) -> bool {
        !self.is_singleton()
    }

                                                     
       
                                                                       
                                                                        
                                                                 
                                                           
       
                                       
                                   
                                   
                                 
       
                
       
                                                                 
                                                                 
       
                                         
       
                  
       
                                                                    
                                                                     
       
                 
                              
       
                                                                 
                                                                   
                                                                  
                              
                      
                                      
                                              
                                      
                                         
                       
           
                              
                                                             
                                                                         
                                                          
                                    
                                                                                 
                                                          
                                                        
                                                  
                    
                                       
                                                                                             
                              
                                                                        
                                              
                              
                        
                        
                 
             
         
           
           
       
                                                                          
                                                                     
       
                 
                               
       
                                                   
                                              
                                               
                  
                                                                          
                                                                  
                
                           
         
           
       
                                                                         
                                              
    pub unsafe fn set_len(&mut self, len: usize) {
        if self.is_singleton() {
                                                                         
                                                                       
            debug_assert!(len == 0, "invalid set_len({}) on empty ThinVec", len);
        } else {
            self.header_mut().set_len(len)
        }
    }

                                                                                             
    unsafe fn set_len_non_singleton(&mut self, len: usize) {
        self.header_mut().set_len(len)
    }

                                                       
       
                
       
                                                              
       
                  
       
           
                               
       
                                      
                    
                                   
           
    pub fn push(&mut self, val: T) {
        let old_len = self.len();
        if old_len == self.capacity() {
            self.reserve(1);
        }
        unsafe {
                                                             
            self.push_unchecked(val);
        }
    }

                                                   
                                                                            
                             
       
                
       
                                                                              
    #[inline]
    unsafe fn push_unchecked(&mut self, val: T) {
        let old_len = self.len();
        debug_assert!(old_len < self.capacity());
        unsafe {
            ptr::write(self.data_raw().add(old_len), val);

                                                                                         
            self.set_len_non_singleton(old_len + 1);
        }
    }

                                                                                
                 
       
                  
       
           
                               
       
                                         
                                       
                                
           
    pub fn pop(&mut self) -> Option<T> {
        let old_len = self.len();
        if old_len == 0 {
            return None;
        }

        unsafe {
            self.set_len_non_singleton(old_len - 1);
            Some(ptr::read(self.data_raw().add(old_len - 1)))
        }
    }

                                                                              
                                       
       
                
       
                                
       
                  
       
           
                               
       
                                         
                         
                                      
                         
                                         
           
    pub fn insert(&mut self, idx: usize, elem: T) {
        let old_len = self.len();

        assert!(idx <= old_len, "Index out of bounds");
        if old_len == self.capacity() {
            self.reserve(1);
        }
        unsafe {
            let ptr = self.data_raw();
            ptr::copy(ptr.add(idx), ptr.add(idx + 1), old_len - idx);
            ptr::write(ptr.add(idx), elem);
            self.set_len_non_singleton(old_len + 1);
        }
    }

                                                                              
                                                   
       
                                                                       
                                                                                   
                                                                             
                                                                                                  
       
                                             
       
                
       
                                           
       
                  
       
           
                               
       
                                       
                                   
                              
           
    pub fn remove(&mut self, idx: usize) -> T {
        let old_len = self.len();

        assert!(idx < old_len, "Index out of bounds");

        unsafe {
            self.set_len_non_singleton(old_len - 1);
            let ptr = self.data_raw();
            let val = ptr::read(self.data_raw().add(idx));
            ptr::copy(ptr.add(idx + 1), ptr.add(idx), old_len - idx - 1);
            val
        }
    }

                                                          
       
                                                                          
       
                                                       
                                                                          
       
                                   
       
                
       
                                           
       
                  
       
           
                               
       
                                                          
       
                                            
                                             
       
                                            
                                      
           
    pub fn swap_remove(&mut self, idx: usize) -> T {
        let old_len = self.len();

        assert!(idx < old_len, "Index out of bounds");

        unsafe {
            let ptr = self.data_raw();
            ptr::swap(ptr.add(idx), ptr.add(old_len - 1));
            self.set_len_non_singleton(old_len - 1);
            ptr::read(ptr.add(old_len - 1))
        }
    }

                                                                          
                 
       
                                                                         
               
       
                                                                          
                                                   
       
                                                                     
                      
       
                  
       
                                                         
       
           
                               
       
                                               
                        
                                
           
       
                                                                            
               
       
           
                               
       
                                         
                        
                                   
           
       
                                                                         
               
       
           
                               
       
                                         
                        
                            
           
       
                                 
                                 
    pub fn truncate(&mut self, len: usize) {
        unsafe {
                                      
            while len < self.len() {
                                                                               
                                                         
                let new_len = self.len() - 1;
                self.set_len_non_singleton(new_len);
                ptr::drop_in_place(self.data_raw().add(new_len));
            }
        }
    }

                                               
       
                                                                     
                      
       
                  
       
           
                               
       
                                       
                  
                              
           
    pub fn clear(&mut self) {
        unsafe {
            ptr::drop_in_place(&mut self[..]);
            self.set_len(0);                          
        }
    }

                                                      
       
                               
       
                  
       
           
                               
                                   
                                              
                                                     
           
    pub fn as_slice(&self) -> &[T] {
        unsafe { slice::from_raw_parts(self.data_raw(), self.len()) }
    }

                                                      
       
                                   
       
                  
       
           
                               
                                  
                                    
                                                                     
           
    pub fn as_mut_slice(&mut self) -> &mut [T] {
        unsafe { slice::from_raw_parts_mut(self.data_raw(), self.len()) }
    }

                                                                                
       
                                                                               
       
                                                     
       
                                                                         
    #[cfg(not(feature = "gecko-ffi"))]
    pub fn reserve(&mut self, additional: usize) {
        let len = self.len();
        let old_cap = self.capacity();
        let min_cap = len.checked_add(additional).unwrap_cap_overflow();
        if min_cap <= old_cap {
            return;
        }
                                                                                       
        let double_cap = if old_cap == 0 {
                                                                                             
            if mem::size_of::<T>() > (!0) / 8 {
                1
            } else {
                4
            }
        } else {
            old_cap.saturating_mul(2)
        };
        let new_cap = max(min_cap, double_cap);
        unsafe {
            self.reallocate(new_cap);
        }
    }

                                                                                
       
                                                                              
                    
    #[cfg(feature = "gecko-ffi")]
    pub fn reserve(&mut self, additional: usize) {
        let elem_size = mem::size_of::<T>();

        let len = self.len();
        let old_cap = self.capacity();
        let min_cap = len.checked_add(additional).unwrap_cap_overflow();
        if min_cap <= old_cap {
            return;
        }

                                                                             
                      
        if elem_size == 0 {
            unsafe {
                self.reallocate(min_cap);
            }
            return;
        }

        let min_cap_bytes = assert_size(min_cap)
            .checked_mul(assert_size(elem_size))
            .and_then(|x| x.checked_add(assert_size(mem::size_of::<Header>())))
            .unwrap();

                                                                          
                                        
        let will_fit = min_cap_bytes.checked_mul(2).is_some();
        if !will_fit {
            panic!("Exceeded maximum nsTArray size");
        }

        const SLOW_GROWTH_THRESHOLD: usize = 8 * 1024 * 1024;

        let bytes = if min_cap > SLOW_GROWTH_THRESHOLD {
                                          
            let old_cap_bytes = old_cap * elem_size + mem::size_of::<Header>();
            let min_growth = old_cap_bytes + (old_cap_bytes >> 3);
            let growth = max(min_growth, min_cap_bytes as usize);

                                             
            const MB: usize = 1 << 20;
            MB * ((growth + MB - 1) / MB)
        } else {
                                                                
            min_cap_bytes.next_power_of_two() as usize
        };

        let cap = (bytes - core::mem::size_of::<Header>()) / elem_size;
        unsafe {
            self.reallocate(cap);
        }
    }

                                                                                    
       
                                                     
       
                                                                         
    pub fn reserve_exact(&mut self, additional: usize) {
        let new_cap = self.len().checked_add(additional).unwrap_cap_overflow();
        let old_cap = self.capacity();
        if new_cap > old_cap {
            unsafe {
                self.reallocate(new_cap);
            }
        }
    }

                                                               
       
                                                                              
                                                                                
       
                  
       
           
                              
       
                                                 
                              
                                       
                            
                                     
           
    pub fn shrink_to_fit(&mut self) {
        let old_cap = self.capacity();
        let new_cap = self.len();
        if new_cap >= old_cap {
            return;
        }
        #[cfg(feature = "gecko-ffi")]
        unsafe {
            let stack_buf = self.auto_array_header_mut();
            if !stack_buf.is_null() && (*stack_buf).cap() >= new_cap {
                                                    
                if stack_buf == self.ptr.as_ptr() {
                    return;
                }
                stack_buf
                    .add(1)
                    .cast::<T>()
                    .copy_from_nonoverlapping(self.data_raw(), new_cap);
                dealloc(self.ptr() as *mut u8, layout::<T>(old_cap));
                self.ptr = NonNull::new_unchecked(stack_buf);
                self.ptr.as_mut().set_len(new_cap);
                return;
            }
        }
        if new_cap == 0 {
            *self = ThinVec::new();
        } else {
            unsafe {
                self.reallocate(new_cap);
            }
        }
    }

                                                             
       
                                                                                  
                                                                             
                 
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                            
                                  
                                
           
           
    pub fn retain<F>(&mut self, mut f: F)
    where
        F: FnMut(&T) -> bool,
    {
        self.retain_mut(|x| f(&*x));
    }

                                                                                                
       
                                                                                      
                                                                             
                 
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                               
                            
                    
                       
           
                                   
           
           
    pub fn retain_mut<F>(&mut self, mut f: F)
    where
        F: FnMut(&mut T) -> bool,
    {
        let len = self.len();
        let mut del = 0;
        {
            let v = &mut self[..];

            for i in 0..len {
                if !f(&mut v[i]) {
                    del += 1;
                } else if del > 0 {
                    v.swap(i - del, i);
                }
            }
        }
        if del > 0 {
            self.truncate(len - del);
        }
    }

                                                                                
       
                                                             
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                                    
       
                                      
       
                                          
           
           
    pub fn dedup_by_key<F, K>(&mut self, mut key: F)
    where
        F: FnMut(&mut T) -> K,
        K: PartialEq<K>,
    {
        self.dedup_by(|a, b| key(a) == key(b))
    }

                                                                            
       
                                                                                            
                                                                                               
                                        
       
                                                             
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                                                   
       
                                                       
       
                                                      
           
           
    #[allow(clippy::swap_ptr_to_ref)]
    pub fn dedup_by<F>(&mut self, mut same_bucket: F)
    where
        F: FnMut(&mut T, &mut T) -> bool,
    {
                                                                                    
        unsafe {
            let ln = self.len();
            if ln <= 1 {
                return;
            }

                                                         
            let p = self.as_mut_ptr();
            let mut r: usize = 1;
            let mut w: usize = 1;

            while r < ln {
                let p_r = p.add(r);
                let p_wm1 = p.add(w - 1);
                if !same_bucket(&mut *p_r, &mut *p_wm1) {
                    if r != w {
                        let p_w = p_wm1.add(1);
                        mem::swap(&mut *p_r, &mut *p_w);
                    }
                    w += 1;
                }
                r += 1;
            }

            self.truncate(w);
        }
    }

                                                          
       
                                                                             
                                                                                
                                                                    
       
                
       
                             
       
                  
       
           
                               
       
                                         
                                    
                             
                                 
           
    pub fn split_off(&mut self, at: usize) -> ThinVec<T> {
        let old_len = self.len();
        let new_vec_len = old_len - at;

        assert!(at <= old_len, "Index out of bounds");

        unsafe {
            let mut new_vec = ThinVec::with_capacity(new_vec_len);

            ptr::copy_nonoverlapping(self.data_raw().add(at), new_vec.data_raw(), new_vec_len);

            new_vec.set_len(new_vec_len);                          
            self.set_len(at);                          

            new_vec
        }
    }

                                                                             
       
                
       
                                                              
       
                  
       
           
                               
       
                                         
                                          
                              
                                            
                             
           
    pub fn append(&mut self, other: &mut ThinVec<T>) {
        self.extend(other.drain(..))
    }

                                                                          
                                                                          
                                                                      
       
                                                                              
                           
       
                
       
                                                                        
                                                               
       
                 
       
                                                                                
                                                                          
                                                                   
       
                  
       
           
                                          
       
                                       
                                                   
                            
                               
       
                                                              
                    
                           
           
    pub fn drain<R>(&mut self, range: R) -> Drain<'_, T>
    where
        R: RangeBounds<usize>,
    {
                                                                      
        let len = self.len();
        let start = match range.start_bound() {
            Bound::Included(&n) => n,
            Bound::Excluded(&n) => n + 1,
            Bound::Unbounded => 0,
        };
        let end = match range.end_bound() {
            Bound::Included(&n) => n + 1,
            Bound::Excluded(&n) => n,
            Bound::Unbounded => len,
        };
        assert!(start <= end);
        assert!(end <= len);

        unsafe {
                                                
            self.set_len(start);                          

            let iter = slice::from_raw_parts(self.data_raw().add(start), end - start).iter();

            Drain {
                iter,
                vec: NonNull::from(self),
                end,
                tail: len - end,
            }
        }
    }

                                                                                   
                                                                            
                                                                      
       
                                                                              
       
                                                                       
                                        
       
                                                                                              
       
                           
       
                                                                   
                                                                                  
                                                           
       
                                                                               
       
                
       
                                                                        
                                                               
       
                  
       
           
                                          
       
                                          
                            
                                                          
                                        
                               
           
    #[inline]
    pub fn splice<R, I>(&mut self, range: R, replace_with: I) -> Splice<'_, I::IntoIter>
    where
        R: RangeBounds<usize>,
        I: IntoIterator<Item = T>,
    {
        Splice {
            drain: self.drain(range),
            replace_with: replace_with.into_iter(),
        }
    }

                                                                                              
       
                                                                             
                                                                                                   
                        
       
                                                                                                  
                                                                                      
                                                                                                  
       
                                                              
       
           
                                            
                                                                               
                                                    
                      
                             
                                            
                                        
                                 
                    
                       
             
         
       
                                              
           
       
                                                                               
                                                                   
       
                                                                                        
                                                              
       
                  
       
                                                                                
       
           
                                          
       
                                                                            
       
                                                                                    
                           
       
                                                     
                                                            
           
    pub fn extract_if<F, R: RangeBounds<usize>>(
        &mut self,
        range: R,
        filter: F,
    ) -> ExtractIf<'_, T, F>
    where
        F: FnMut(&mut T) -> bool,
    {
                                                                                                                                      
        fn slice_index_fail(start: usize, end: usize, len: usize) -> ! {
            if start > len {
                panic!(
                    "range start index {} out of range for slice of length {}",
                    start, len
                )
            }

            if end > len {
                panic!(
                    "range end index {} out of range for slice of length {}",
                    end, len
                )
            }

            if start > end {
                panic!("slice index starts at {} but ends at {}", start, end)
            }

                                                                      
                                                     
            panic!(
                "range end index {} out of range for slice of length {}",
                end, len
            )
        }

                                                                                                                                           
        pub fn slice_range<R>(range: R, bounds: ops::RangeTo<usize>) -> ops::Range<usize>
        where
            R: ops::RangeBounds<usize>,
        {
            let len = bounds.end;

            let end = match range.end_bound() {
                ops::Bound::Included(&end) if end >= len => slice_index_fail(0, end, len),
                                                                                  
                ops::Bound::Included(&end) => end + 1,

                ops::Bound::Excluded(&end) if end > len => slice_index_fail(0, end, len),
                ops::Bound::Excluded(&end) => end,
                ops::Bound::Unbounded => len,
            };

            let start = match range.start_bound() {
                ops::Bound::Excluded(&start) if start >= end => slice_index_fail(start, end, len),
                                                                                      
                ops::Bound::Excluded(&start) => start + 1,

                ops::Bound::Included(&start) if start > end => slice_index_fail(start, end, len),
                ops::Bound::Included(&start) => start,

                ops::Bound::Unbounded => 0,
            };

            ops::Range { start, end }
        }

        let old_len = self.len();
        let ops::Range { start, end } = slice_range(range, ..old_len);

                                                                    
        unsafe {
            self.set_len(0);
        }
        ExtractIf {
            vec: self,
            idx: start,
            del: 0,
            end,
            old_len,
            pred: filter,
        }
    }

                                                                               
                                                                       
    unsafe fn reallocate(&mut self, new_cap: usize) {
        debug_assert!(new_cap > 0);
        if self.has_allocation() {
            let old_cap = self.capacity();
            let ptr = realloc(
                self.ptr() as *mut u8,
                layout::<T>(old_cap),
                alloc_size::<T>(new_cap),
            ) as *mut Header;

            if ptr.is_null() {
                handle_alloc_error(layout::<T>(new_cap))
            }
            (*ptr).set_cap_and_auto(new_cap, (*ptr).is_auto());
            self.ptr = NonNull::new_unchecked(ptr);
        } else {
            let new_header = header_with_capacity::<T>(new_cap, self.is_auto_array());

                                                                               
                                                                                    
                                                                                          
              
                                                                             
                                                                                  
                                                                                    
                                                     
              
                                                                                         
                                                        
            let len = self.len();
            if cfg!(feature = "gecko-ffi") && len > 0 {
                new_header
                    .as_ptr()
                    .add(1)
                    .cast::<T>()
                    .copy_from_nonoverlapping(self.data_raw(), len);
                self.set_len_non_singleton(0);
            }

            self.ptr = new_header;
        }
    }

    #[inline]
    #[allow(unused_unsafe)]
    fn is_singleton(&self) -> bool {
        unsafe { self.ptr.as_ptr() as *const Header == &EMPTY_HEADER }
    }

    #[cfg(feature = "gecko-ffi")]
    #[inline]
    fn auto_array_header_mut(&mut self) -> *mut Header {
        if !self.is_auto_array() {
            return ptr::null_mut();
        }
        unsafe { (self as *mut Self).byte_add(AUTO_ARRAY_HEADER_OFFSET) as *mut Header }
    }

    #[cfg(feature = "gecko-ffi")]
    #[inline]
    fn auto_array_header(&self) -> *const Header {
        if !self.is_auto_array() {
            return ptr::null_mut();
        }
        unsafe { (self as *const Self).byte_add(AUTO_ARRAY_HEADER_OFFSET) as *const Header }
    }

    #[inline]
    fn is_auto_array(&self) -> bool {
        unsafe { self.ptr.as_ref().is_auto() }
    }

    #[inline]
    fn uses_stack_allocated_buffer(&self) -> bool {
        #[cfg(feature = "gecko-ffi")]
        return self.auto_array_header() == self.ptr.as_ptr();
        #[cfg(not(feature = "gecko-ffi"))]
        return false;
    }

    #[inline]
    fn has_allocation(&self) -> bool {
        !self.is_singleton() && !self.uses_stack_allocated_buffer()
    }
}

impl<T: Clone> ThinVec<T> {
                                                                         
       
                                                                          
                                                                  
                                                                         
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                         
                               
                                                     
       
                                            
                         
                                
           
           
    pub fn resize(&mut self, new_len: usize, value: T) {
        let old_len = self.len();

        if new_len > old_len {
            let additional = new_len - old_len;
            self.reserve(additional);
            for _ in 1..additional {
                self.push(value.clone());
            }
                                                                                
            if additional > 0 {
                self.push(value);
            }
        } else if new_len < old_len {
            self.truncate(new_len);
        }
    }

                                                                    
       
                                                                              
                                                                      
       
                                                                       
                                                                      
                                                                         
                   
       
                  
       
           
                               
       
                                   
                                          
                                      
           
       
                                   
    pub fn extend_from_slice(&mut self, other: &[T]) {
        self.extend(other.iter().cloned())
    }
}

impl<T: PartialEq> ThinVec<T> {
                                                            
       
                                                             
       
                  
       
                                                                               
                                                        
                                                         
                                             
                     
                                               
       
                    
       
                                      
           
           
    pub fn dedup(&mut self) {
        self.dedup_by(|a, b| a == b)
    }
}

impl<T> Drop for ThinVec<T> {
    #[inline]
    fn drop(&mut self) {
        #[cold]
        #[inline(never)]
        fn drop_non_singleton<T>(this: &mut ThinVec<T>) {
            unsafe {
                ptr::drop_in_place(&mut this[..]);

                if this.uses_stack_allocated_buffer() {
                    return;
                }

                dealloc(this.ptr() as *mut u8, layout::<T>(this.capacity()))
            }
        }

        if !self.is_singleton() {
            drop_non_singleton(self);
        }
    }
}

impl<T> Deref for ThinVec<T> {
    type Target = [T];

    fn deref(&self) -> &[T] {
        self.as_slice()
    }
}

impl<T> DerefMut for ThinVec<T> {
    fn deref_mut(&mut self) -> &mut [T] {
        self.as_mut_slice()
    }
}

impl<T> Borrow<[T]> for ThinVec<T> {
    fn borrow(&self) -> &[T] {
        self.as_slice()
    }
}

impl<T> BorrowMut<[T]> for ThinVec<T> {
    fn borrow_mut(&mut self) -> &mut [T] {
        self.as_mut_slice()
    }
}

impl<T> AsRef<[T]> for ThinVec<T> {
    fn as_ref(&self) -> &[T] {
        self.as_slice()
    }
}

impl<T> Extend<T> for ThinVec<T> {
    #[inline]
    fn extend<I>(&mut self, iter: I)
    where
        I: IntoIterator<Item = T>,
    {
        let mut iter = iter.into_iter();
        let hint = iter.size_hint().0;
        if hint > 0 {
            self.reserve(hint);
            for x in iter.by_ref().take(hint) {
                                                                                            
                                            
                unsafe {
                    self.push_unchecked(x);
                }
            }
        }

                                                          
                                                                  
        for x in iter {
            self.push(x);
        }
    }
}

impl<T: fmt::Debug> fmt::Debug for ThinVec<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt::Debug::fmt(&**self, f)
    }
}

impl<T> Hash for ThinVec<T>
where
    T: Hash,
{
    fn hash<H>(&self, state: &mut H)
    where
        H: Hasher,
    {
        self[..].hash(state);
    }
}

impl<T> PartialOrd for ThinVec<T>
where
    T: PartialOrd,
{
    #[inline]
    fn partial_cmp(&self, other: &ThinVec<T>) -> Option<Ordering> {
        self[..].partial_cmp(&other[..])
    }
}

impl<T> Ord for ThinVec<T>
where
    T: Ord,
{
    #[inline]
    fn cmp(&self, other: &ThinVec<T>) -> Ordering {
        self[..].cmp(&other[..])
    }
}

impl<A, B> PartialEq<ThinVec<B>> for ThinVec<A>
where
    A: PartialEq<B>,
{
    #[inline]
    fn eq(&self, other: &ThinVec<B>) -> bool {
        self[..] == other[..]
    }
}

impl<A, B> PartialEq<Vec<B>> for ThinVec<A>
where
    A: PartialEq<B>,
{
    #[inline]
    fn eq(&self, other: &Vec<B>) -> bool {
        self[..] == other[..]
    }
}

impl<A, B> PartialEq<[B]> for ThinVec<A>
where
    A: PartialEq<B>,
{
    #[inline]
    fn eq(&self, other: &[B]) -> bool {
        self[..] == other[..]
    }
}

impl<'a, A, B> PartialEq<&'a [B]> for ThinVec<A>
where
    A: PartialEq<B>,
{
    #[inline]
    fn eq(&self, other: &&'a [B]) -> bool {
        self[..] == other[..]
    }
}

                       
                                                                                                              
#[cfg(feature = "serde")]
impl<T: serde::Serialize> serde::Serialize for ThinVec<T> {
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: serde::Serializer,
    {
        serializer.collect_seq(self.as_slice())
    }
}

#[cfg(feature = "serde")]
impl<'de, T: serde::Deserialize<'de>> serde::Deserialize<'de> for ThinVec<T> {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: serde::Deserializer<'de>,
    {
        use serde::de::{SeqAccess, Visitor};
        use serde::Deserialize;

        struct ThinVecVisitor<T>(PhantomData<T>);

        impl<'de, T: Deserialize<'de>> Visitor<'de> for ThinVecVisitor<T> {
            type Value = ThinVec<T>;

            fn expecting(&self, formatter: &mut fmt::Formatter) -> fmt::Result {
                write!(formatter, "a sequence")
            }

            fn visit_seq<SA>(self, mut seq: SA) -> Result<Self::Value, SA::Error>
            where
                SA: SeqAccess<'de>,
            {
                                 
                                                                                                                                     
                let initial_capacity = seq.size_hint().unwrap_or_default().min(4096);
                let mut values = ThinVec::<T>::with_capacity(initial_capacity);

                while let Some(value) = seq.next_element()? {
                    values.push(value);
                }

                Ok(values)
            }
        }

        deserializer.deserialize_seq(ThinVecVisitor::<T>(PhantomData))
    }
}

#[cfg(feature = "malloc_size_of")]
impl<T> MallocShallowSizeOf for ThinVec<T> {
    fn shallow_size_of(&self, ops: &mut MallocSizeOfOps) -> usize {
        if self.capacity() == 0 {
                                                                    
            return 0;
        }

        assert_eq!(
            std::mem::size_of::<Self>(),
            std::mem::size_of::<*const ()>()
        );
        unsafe { ops.malloc_size_of(*(self as *const Self as *const *const ())) }
    }
}

#[cfg(feature = "malloc_size_of")]
impl<T: MallocSizeOf> MallocSizeOf for ThinVec<T> {
    fn size_of(&self, ops: &mut MallocSizeOfOps) -> usize {
        let mut n = self.shallow_size_of(ops);
        for elem in self.iter() {
            n += elem.size_of(ops);
        }
        n
    }
}

macro_rules! array_impls {
    ($($N:expr)*) => {$(
        impl<A, B> PartialEq<[B; $N]> for ThinVec<A> where A: PartialEq<B> {
            #[inline]
            fn eq(&self, other: &[B; $N]) -> bool { self[..] == other[..] }
        }

        impl<'a, A, B> PartialEq<&'a [B; $N]> for ThinVec<A> where A: PartialEq<B> {
            #[inline]
            fn eq(&self, other: &&'a [B; $N]) -> bool { self[..] == other[..] }
        }
    )*}
}

array_impls! {
    0  1  2  3  4  5  6  7  8  9
    10 11 12 13 14 15 16 17 18 19
    20 21 22 23 24 25 26 27 28 29
    30 31 32
}

impl<T> Eq for ThinVec<T> where T: Eq {}

impl<T> IntoIterator for ThinVec<T> {
    type Item = T;
    type IntoIter = IntoIter<T>;

    fn into_iter(self) -> IntoIter<T> {
        IntoIter {
            vec: self,
            start: 0,
        }
    }
}

impl<'a, T> IntoIterator for &'a ThinVec<T> {
    type Item = &'a T;
    type IntoIter = slice::Iter<'a, T>;

    fn into_iter(self) -> slice::Iter<'a, T> {
        self.iter()
    }
}

impl<'a, T> IntoIterator for &'a mut ThinVec<T> {
    type Item = &'a mut T;
    type IntoIter = slice::IterMut<'a, T>;

    fn into_iter(self) -> slice::IterMut<'a, T> {
        self.iter_mut()
    }
}

impl<T> Clone for ThinVec<T>
where
    T: Clone,
{
    #[inline]
    fn clone(&self) -> ThinVec<T> {
        #[cold]
        #[inline(never)]
        fn clone_non_singleton<T: Clone>(this: &ThinVec<T>) -> ThinVec<T> {
            let len = this.len();
            let mut new_vec = ThinVec::<T>::with_capacity(len);
            let mut data_raw = new_vec.data_raw();
            for x in this.iter() {
                unsafe {
                    ptr::write(data_raw, x.clone());
                    data_raw = data_raw.add(1);
                }
            }
            unsafe {
                                                                        
                                   
                new_vec.set_len(len);                          
            }
            new_vec
        }

        if self.is_singleton() {
            ThinVec::new()
        } else {
            clone_non_singleton(self)
        }
    }
}

impl<T> Default for ThinVec<T> {
    fn default() -> ThinVec<T> {
        ThinVec::new()
    }
}

impl<T> FromIterator<T> for ThinVec<T> {
    #[inline]
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> ThinVec<T> {
        let mut vec = ThinVec::new();
        vec.extend(iter);
        vec
    }
}

impl<T: Clone> From<&[T]> for ThinVec<T> {
                                                                   
       
                  
       
           
                                          
       
                                                                      
           
    fn from(s: &[T]) -> ThinVec<T> {
        s.iter().cloned().collect()
    }
}

impl<T: Clone> From<&mut [T]> for ThinVec<T> {
                                                                   
       
                  
       
           
                                          
       
                                                                          
           
    fn from(s: &mut [T]) -> ThinVec<T> {
        s.iter().cloned().collect()
    }
}

impl<T, const N: usize> From<[T; N]> for ThinVec<T> {
                                                             
       
                  
       
           
                                          
       
                                                                 
           
    fn from(s: [T; N]) -> ThinVec<T> {
        core::iter::IntoIterator::into_iter(s).collect()
    }
}

impl<T> From<Box<[T]>> for ThinVec<T> {
                                                                        
                                     
       
                                                                          
       
                  
       
           
                                          
       
                                                                     
                                                         
           
    fn from(s: Box<[T]>) -> Self {
                                                                         
        Vec::from(s).into_iter().collect()
    }
}

impl<T> From<Vec<T>> for ThinVec<T> {
                                              
       
                                                            
       
                  
       
           
                                          
       
                                        
                                                         
           
    fn from(s: Vec<T>) -> Self {
        s.into_iter().collect()
    }
}

impl<T> From<ThinVec<T>> for Vec<T> {
                                              
       
                                                            
       
                  
       
           
                                          
       
                                                 
                                                
           
    fn from(s: ThinVec<T>) -> Self {
        s.into_iter().collect()
    }
}

impl<T> From<ThinVec<T>> for Box<[T]> {
                                            
       
                                                                  
                                                               
       
                                                                          
       
                  
       
           
                                          
                                                                                            
           
    fn from(v: ThinVec<T>) -> Self {
        v.into_iter().collect()
    }
}

impl From<&str> for ThinVec<u8> {
                                                                 
       
                  
       
           
                                          
       
                                                                      
           
    fn from(s: &str) -> ThinVec<u8> {
        From::from(s.as_bytes())
    }
}

impl<T, const N: usize> TryFrom<ThinVec<T>> for [T; N] {
    type Error = ThinVec<T>;

                                                                 
                                                                
       
                  
       
           
                                          
                                  
       
                                                                 
                                                             
           
       
                                                                   
           
                                          
                                  
       
                                                                                
                                                                    
           
       
                                                                      
                                                               
           
                                          
                                  
       
                                                 
                 
                      
                                                   
                            
                            
           
    fn try_from(mut vec: ThinVec<T>) -> Result<[T; N], ThinVec<T>> {
        if vec.len() != N {
            return Err(vec);
        }

                                                 
        unsafe { vec.set_len(0) };

                                                                        
                                                                  
                                                            
                                                          
                                                     
        let array = unsafe { ptr::read(vec.data_raw() as *const [T; N]) };
        Ok(array)
    }
}

                                           
   
                                                            
                                             
   
             
   
       
                           
   
                               
                                                    
       
pub struct IntoIter<T> {
    vec: ThinVec<T>,
    start: usize,
}

impl<T> IntoIter<T> {
                                                                
       
                  
       
           
                               
       
                                           
                                            
                                                           
                                          
                                                      
           
    pub fn as_slice(&self) -> &[T] {
        unsafe { slice::from_raw_parts(self.vec.data_raw().add(self.start), self.len()) }
    }

                                                                        
       
                  
       
           
                               
       
                                           
                                            
                                                           
                                          
                                                   
                                                   
                                                   
           
    pub fn as_mut_slice(&mut self) -> &mut [T] {
        unsafe { &mut *self.as_raw_mut_slice() }
    }

    fn as_raw_mut_slice(&mut self) -> *mut [T] {
        unsafe { ptr::slice_from_raw_parts_mut(self.vec.data_raw().add(self.start), self.len()) }
    }
}

impl<T> Iterator for IntoIter<T> {
    type Item = T;
    fn next(&mut self) -> Option<T> {
        if self.start == self.vec.len() {
            None
        } else {
            unsafe {
                let old_start = self.start;
                self.start += 1;
                Some(ptr::read(self.vec.data_raw().add(old_start)))
            }
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let len = self.vec.len() - self.start;
        (len, Some(len))
    }
}

impl<T> DoubleEndedIterator for IntoIter<T> {
    fn next_back(&mut self) -> Option<T> {
        if self.start == self.vec.len() {
            None
        } else {
            self.vec.pop()
        }
    }
}

impl<T> ExactSizeIterator for IntoIter<T> {}

impl<T> core::iter::FusedIterator for IntoIter<T> {}

                                                                                                 
#[cfg(feature = "unstable")]
unsafe impl<T> core::iter::TrustedLen for IntoIter<T> {}

impl<T> Drop for IntoIter<T> {
    #[inline]
    fn drop(&mut self) {
        #[cold]
        #[inline(never)]
        fn drop_non_singleton<T>(this: &mut IntoIter<T>) {
            unsafe {
                let mut vec = mem::replace(&mut this.vec, ThinVec::new());
                ptr::drop_in_place(&mut vec[this.start..]);
                vec.set_len_non_singleton(0)
            }
        }

        if !self.vec.is_singleton() {
            drop_non_singleton(self);
        }
    }
}

impl<T: fmt::Debug> fmt::Debug for IntoIter<T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_tuple("IntoIter").field(&self.as_slice()).finish()
    }
}

impl<T> AsRef<[T]> for IntoIter<T> {
    fn as_ref(&self) -> &[T] {
        self.as_slice()
    }
}

impl<T: Clone> Clone for IntoIter<T> {
    #[allow(clippy::into_iter_on_ref)]
    fn clone(&self) -> Self {
                                                                                  
        self.as_slice()
            .into_iter()
            .cloned()
            .collect::<ThinVec<_>>()
            .into_iter()
    }
}

                                         
   
                                                   
                                   
   
             
   
       
                           
   
                                   
                                               
       
pub struct Drain<'a, T> {
                                                                                          
                                                                                   
                                                                  
      
                                                                                            
                                                                                               
                                                                                              
                        
      
                                                                                               
                                                                                               
                                                                                          
                                                                                           
                                                                                          
                                                                  
      
                                                                                           
                   
      
              
      
                                     
                                    
                                   
                                          
          
      
                                                                                           
                 
      
              
                                     
                                    
                                   
                                           
          
      
                                                                                     
                                                                                     
                                                                                
                                               
      
              
                                     
                                    
                                   
                                          
          
      
                               
      
              
                                     
                                    
                            
                                
          
      
                                                                                
                                                                            
                                                     
       
                                                                           
                                                                                   
                               
    iter: Iter<'a, T>,
                                                                                     
                                                                                  
                                                                                             
       
                                                                                 
                                                                    
    vec: NonNull<ThinVec<T>>,
                                                                                             
    end: usize,
                               
    tail: usize,
}

impl<'a, T> Iterator for Drain<'a, T> {
    type Item = T;
    fn next(&mut self) -> Option<T> {
        self.iter.next().map(|x| unsafe { ptr::read(x) })
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.iter.size_hint()
    }
}

impl<'a, T> DoubleEndedIterator for Drain<'a, T> {
    fn next_back(&mut self) -> Option<T> {
        self.iter.next_back().map(|x| unsafe { ptr::read(x) })
    }
}

impl<'a, T> ExactSizeIterator for Drain<'a, T> {}

                                                                  
#[cfg(feature = "unstable")]
unsafe impl<T> core::iter::TrustedLen for Drain<'_, T> {}

impl<T> core::iter::FusedIterator for Drain<'_, T> {}

impl<'a, T> Drop for Drain<'a, T> {
    fn drop(&mut self) {
                                            
        for _ in self.by_ref() {}

                                                                       
        unsafe {
            let vec = self.vec.as_mut();

                                                
            if !vec.is_singleton() {
                let old_len = vec.len();
                let start = vec.data_raw().add(old_len);
                let end = vec.data_raw().add(self.end);
                ptr::copy(end, start, self.tail);
                vec.set_len_non_singleton(old_len + self.tail);
            }
        }
    }
}

impl<T: fmt::Debug> fmt::Debug for Drain<'_, T> {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_tuple("Drain").field(&self.iter.as_slice()).finish()
    }
}

impl<'a, T> Drain<'a, T> {
                                                                
       
                  
       
           
                               
       
                                               
                                      
                                                       
                                      
                                                  
           
    #[must_use]
    pub fn as_slice(&self) -> &[T] {
                                                                        
                                                                                   
        self.iter.as_slice()
    }
}

impl<'a, T> AsRef<[T]> for Drain<'a, T> {
    fn as_ref(&self) -> &[T] {
        self.as_slice()
    }
}

                                      
   
                                                    
                                   
   
             
   
       
                           
   
                                   
                     
                                                       
       
#[derive(Debug)]
pub struct Splice<'a, I: Iterator + 'a> {
    drain: Drain<'a, I::Item>,
    replace_with: I,
}

impl<I: Iterator> Iterator for Splice<'_, I> {
    type Item = I::Item;

    fn next(&mut self) -> Option<Self::Item> {
        self.drain.next()
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.drain.size_hint()
    }
}

impl<I: Iterator> DoubleEndedIterator for Splice<'_, I> {
    fn next_back(&mut self) -> Option<Self::Item> {
        self.drain.next_back()
    }
}

impl<I: Iterator> ExactSizeIterator for Splice<'_, I> {}

impl<I: Iterator> Drop for Splice<'_, I> {
    fn drop(&mut self) {
                                                   
        self.drain.by_ref().for_each(drop);

        unsafe {
                                                                             
                                                             
            if self.drain.tail == 0 {
                self.drain.vec.as_mut().extend(self.replace_with.by_ref());
                return;
            }

                                                    
            if !self.drain.fill(&mut self.replace_with) {
                return;
            }

                                                                              
            let (lower_bound, _upper_bound) = self.replace_with.size_hint();
            if lower_bound > 0 {
                self.drain.move_tail(lower_bound);
                if !self.drain.fill(&mut self.replace_with) {
                    return;
                }
            }

                                              
                                                                                               
            let mut collected = self
                .replace_with
                .by_ref()
                .collect::<Vec<I::Item>>()
                .into_iter();
                                          
            if collected.len() > 0 {
                self.drain.move_tail(collected.len());
                let filled = self.drain.fill(&mut collected);
                debug_assert!(filled);
                debug_assert_eq!(collected.len(), 0);
            }
        }
                                                                                   
    }
}

#[cfg(feature = "gecko-ffi")]
#[repr(C, align(8))]
struct AutoBuffer<T, const N: usize> {
    header: Header,
    buffer: mem::MaybeUninit<[T; N]>,
}

#[doc(hidden)]
#[cfg(feature = "gecko-ffi")]
#[repr(C)]
pub struct AutoThinVec<T, const N: usize> {
    inner: ThinVec<T>,
    buffer: AutoBuffer<T, N>,
    _pinned: std::marker::PhantomPinned,
}

#[cfg(feature = "gecko-ffi")]
impl<T, const N: usize> AutoThinVec<T, N> {
                                                          
    #[inline]
    #[doc(hidden)]
    pub fn new_unpinned() -> Self {
                                                     
        assert!(
            std::mem::align_of::<T>() <= 8,
            "Can't handle alignments greater than 8"
        );
        assert_eq!(std::mem::offset_of!(Self, buffer), AUTO_ARRAY_HEADER_OFFSET);
        Self {
            inner: ThinVec::new(),
            buffer: AutoBuffer {
                header: Header {
                    _len: 0,
                    _cap: pack_capacity_and_auto(N as SizeType, true),
                },
                buffer: mem::MaybeUninit::uninit(),
            },
            _pinned: std::marker::PhantomPinned,
        }
    }

                                                                                                  
                                                                             
                                        
    pub fn as_mut_ptr(self: std::pin::Pin<&mut Self>) -> *mut ThinVec<T> {
        debug_assert!(self.is_auto_array());
        unsafe { &mut self.get_unchecked_mut().inner }
    }

    #[inline]
    pub unsafe fn shrink_to_fit_known_singleton(self: std::pin::Pin<&mut Self>) {
        debug_assert!(self.is_singleton());
        let this = unsafe { self.get_unchecked_mut() };
        this.buffer.header.set_len(0);
                                                                
        this.inner.ptr = NonNull::new_unchecked(&mut this.buffer.header);
        debug_assert!(this.inner.is_auto_array());
        debug_assert!(this.inner.uses_stack_allocated_buffer());
    }

    pub fn shrink_to_fit(self: std::pin::Pin<&mut Self>) {
        let this = unsafe { self.get_unchecked_mut() };
        this.inner.shrink_to_fit();
        debug_assert!(this.inner.is_auto_array());
    }
}

                                                                          
#[cfg(feature = "gecko-ffi")]
impl<T, const N: usize> Deref for AutoThinVec<T, N> {
    type Target = ThinVec<T>;

    fn deref(&self) -> &Self::Target {
        &self.inner
    }
}

                                                                                  
   
                                                                                
                                                     
#[cfg(feature = "gecko-ffi")]
#[macro_export]
macro_rules! auto_thin_vec {
    (let $name:ident : [$ty:ty; $cap:literal]) => {
        let auto_vec = $crate::AutoThinVec::<$ty, $cap>::new_unpinned();
        let mut $name = core::pin::pin!(auto_vec);
        unsafe { $name.as_mut().shrink_to_fit_known_singleton() };
    };
}

                                             
impl<T> Drain<'_, T> {
                                                                            
                                 
                                                                                               
                                                                                                     
    unsafe fn fill<I: Iterator<Item = T>>(&mut self, replace_with: &mut I) -> bool {
        let vec = unsafe { self.vec.as_mut() };
        let range_start = vec.len();
        let range_end = self.end;
        let range_slice = unsafe {
            slice::from_raw_parts_mut(vec.data_raw().add(range_start), range_end - range_start)
        };

        for place in range_slice {
            if let Some(new_item) = replace_with.next() {
                unsafe { ptr::write(place, new_item) };
                vec.set_len(vec.len() + 1);
            } else {
                return false;
            }
        }
        true
    }

                                                               
    unsafe fn move_tail(&mut self, additional: usize) {
        let vec = unsafe { self.vec.as_mut() };
        let len = self.end + self.tail;
        vec.reserve(len.checked_add(additional).unwrap_cap_overflow());

        let new_tail_start = self.end + additional;
        unsafe {
            let src = vec.data_raw().add(self.end);
            let dst = vec.data_raw().add(new_tail_start);
            ptr::copy(src, dst, self.tail);
        }
        self.end = new_tail_start;
    }
}

                                                                                                  
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct ExtractIf<'a, T, F> {
    vec: &'a mut ThinVec<T>,
                                                                                
    idx: usize,
                                                                                                    
    end: usize,
                                                                      
    del: usize,
                                                       
    old_len: usize,
                                  
    pred: F,
}

impl<T, F> Iterator for ExtractIf<'_, T, F>
where
    F: FnMut(&mut T) -> bool,
{
    type Item = T;

    fn next(&mut self) -> Option<T> {
        unsafe {
            let v = self.vec.data_raw();
            while self.idx < self.end {
                let i = self.idx;
                let drained = (self.pred)(&mut *v.add(i));
                                                                                 
                                                                                 
                                         
                self.idx += 1;
                if drained {
                    self.del += 1;
                    return Some(ptr::read(v.add(i)));
                } else if self.del > 0 {
                    let del = self.del;
                    let src: *const T = v.add(i);
                    let dst: *mut T = v.add(i - del);
                    ptr::copy_nonoverlapping(src, dst, 1);
                }
            }
            None
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        (0, Some(self.end - self.idx))
    }
}

impl<A, F> Drop for ExtractIf<'_, A, F> {
    fn drop(&mut self) {
        unsafe {
            if self.idx < self.old_len && self.del > 0 {
                                                                              
                                                                            
                                                                              
                                                                                 
                                                                                
                                                                  
                let ptr = self.vec.data_raw();
                let src = ptr.add(self.idx);
                let dst = src.sub(self.del);
                let tail_len = self.old_len - self.idx;
                src.copy_to(dst, tail_len);
            }

            self.vec.set_len(self.old_len - self.del);
        }
    }
}

                                                                      
                                   
                                                              
#[cfg(feature = "std")]
impl std::io::Write for ThinVec<u8> {
    #[inline]
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        self.extend_from_slice(buf);
        Ok(buf.len())
    }

    #[inline]
    fn write_all(&mut self, buf: &[u8]) -> std::io::Result<()> {
        self.extend_from_slice(buf);
        Ok(())
    }

    #[inline]
    fn flush(&mut self) -> std::io::Result<()> {
        Ok(())
    }
}

                              

            
           
                                  
                                              

           
                       
                               
                                                               

                                                                       
     

           
                          
                             
     

           
                                  
                                      
                                                                           

                                      
                                                                           

                                      
                                                                           
     

           
                                                    
                                                               
                          
                           

                                          
                                                 
     

           
                          
                                               
                                               
                                                      
     

           
                     
                                   
                                     
                  
                                    
                
                                    
                          
                                     
                      
                                    
                                       
                                    
                                      
                                     
     

           
                           
                                         
                                   
                                
                         
         
                            
                                    
     

           
                                   
                                         
                                   
                                      
                         
         
                            
                                    
     

           
                                      
                                            
                                   
                                
                         
         
                            
                                       
     

           
                   
                                   
                                             
                      
     

           
                           
                                             
                                
                                     

                                                                        
                                 
                                                       

                                                                        
                                       
                                                       

                                                 
                                       
                                 
     

           
                                  
                                                          
                
                               
         
                                          
                                         
     

           
                     
                                          
                               
                                    
                                

                  
                               
                                    
                                

                  
                  
                               
                                   
                                    

                  
                               
                                   
                                

                  
                  
                               
                                   
                                    

                  
                               
                                   
                                

                  
                               
                                   
                                
     

           
                                       
         
                                              
                                   
                                        
                                  
                                    
                                            

                                      
                                   
                                        
                                    
         

         
                                          
                                                 

                                          
                                        
                                    
                               
             
         

         
                                              
                                             

                                        
                                  
                              
             

                                   
                                        
                                    
         

         
                                              
                                                  

                                        
                                       
                              
             

                                   
                                        
                                    
         

         
                                              
                          
                                   
                                        
                                    

                          
                                   
                                        
                                    
         

         
                                              
                              
                                   
                                        
                                    
         

         
                                              
                                     
                                   
                                        
                                    

                                     
                                          
                                      
         

         
                                              
                                                  
                                 

                                   
                                        
                                    

                                       
                                            
                                        
         

         
                                              
                         

                                   
                                        
                                    
         

         
                                              
                               

                                   
                                        
                                    
         

         
                                              
                         

                                   
                                        
                                    
         

         
                                                     

                                   
                                        
                                    
         

         
                                              

                                   
                                        
                                    
         

         
                                              
                                         

                                   
                                        
                                    
         

         
                                              
                                             

                                   
                                        
                                    
         

         
                                              
                                   

                                   
                                        
                                    
         

         
                                              
                                              

                                   
                                        
                                    
         

         
                                          
                              

                                   
                                        
                                    
         
     

           
                     
                                          
                                  
                  
                
                                   

                           
                                   
     
 

            
               
                                            

                 
                       
               
                                   
      
                           
                    

                            
                           
     

                                       
                            
                             
         
     

           
                                
                                                                
     

           
                           
                          
                          
                          
         

                                                
         
                                 
                                  
                                  
              
                                   
                                    
               
                                   
                                    
               

                                                                            
                                                                       
                                                                      
                       

                                                                               
         

                               
                               
     

           
                       
                                   
                                    

                     
                                   

                        
                      
         

                                    
                      
                                    

                   

                      
                                   
     

           
                      
                                            
                                   
                            
                           

                       
                       
                     
         

                         

                        
                        
                     
         

                         

                                                       
                                                       

                           
                                   
                   

                                   
                                    

                    
                                   

                      
                            
         
                                       
                                           
                                   
               
                        
         

                               
     

                                             
               
                              
                                        
                                 

                                   
                                           

                                    
                         

                                   
                                                 
         
      

           
                              
                                                  
         
                                         
                                        
                            
                        
             
         

                                           
     

           
                            
                                                  
         
                                         
                                     
                            
                        
             
         

                                           
     

           
                            
                                                  
         
                                                       
             
                                      
                                                      
             
                           
                        
             

             
                                        
                                                           
             
                            
                        
             
         

                                            
     

           
                     
                                          
                                   

                                 

                          
                         
                                             
                                         
     

           
                          
                                
                                                                                      
                                                                       
                     
                             
                             

                
                             
                             

                      
                           
                           

                      
                             
                            
     

           
                      
                                            
                                    
                                
     

           
                          
                                            
                      
                            
                   
                   
                  
           
                                   
     

           
                     
                                                   
                          
                      
                             
         
                                       
                                         
                                            
                                                     
                                                        
                                                        
                                                        
                                                                 
     

           
                            
                                                   
                          
                                        
                             
         
                                       
                                           
                                               
                                                           
                                                               
                                                               
                                                               
                                                                           
     

           
                        
                                                                   
                                                       

                                                      

                                                                                            
                             
                           
                           
                    
             
           

                                                   
     

           
                            
                                                                                                    
                   
                                                                                                    
                   
                                                                                                    
                   
                                                                           
                                         
     

           
                            
                                   
                               
                   
                               
                   
                               
                                      
                                      
                                  

                                        
                   
                                        
                   
                                        

                        

                                            
                   
                                            
                   
                                            

                                
                
                         
         
                                            
     

           
                         
                   
                                                                
                                      
          
                   
                                                                 
                                             
          
                   
                                                                 
                                           
          
                   
                                                                 
                                             
          
     

           
                         
                                                   

                                                                                 

                                                
                                                
                                                
     

           
                                 
                                  
                         
                            
                                
                        
                               
                 
             
         

                                                                           
                                        
                      
                                        
                      
                                        
     

           
                   
                                 
                            
                               
                                
                                               
                                    
                                                      
                 
             
         

                                                                                      
                      
     

           
                     
                                     
                             
     

           
                   
                                   
                                     
                       
     

           
                   
                                     
                                         
                         
     

           
                   
                                     
                                         
                        
     

           
                   
                                     
                                         
                          
     

           
                   
                                     
                                         
                         
     

           
                   
                                     
                                         
                         
     

           
                   
                                 
                                            
                           
     

           
                          
                                     
                                   
                      
                         
         
                                    
     

           
                                  
                                     
                                   
                                        
                         
         
                                    
     

           
                                     
                                        
                                   
                      
                         
         
                                       
     

           
                           
                                         
                                   
                                
                         
         
                            
                                    
     

           
                                   
                                         
                                   
                                      
                         
         
                            
                                    
     

           
                                      
                                            
                                   
                                
                         
         
                            
                                       
     

           
                   
                                   
                                             
                      
     

           
                           
                                             
                                
                                     

                                                                        
                                 
                                                       

                                                                        
                                       
                                                       

                                                 
                                       
                                 
     

           
                                     
                                                       
                                  
                                   

                                                                         
                                  
                                          

                                                                              
                                  
                                                

                                                                         
                                  
                                                           

                                                                         
                                 
                                          
     

           
                                      
                                  
                                                                     
                
                                          
         
                                                     
                                                    

                                                                     
                
                                          
         
                                                                            
                                                    
     

           
                   
                                             
                                             
                       
     

           
                      
                                             
                             
                                          
                                              
                                 
                                           
     

           
                                      
                                             
                             
                                                                          
                                              
                                
                                                                 
                                           
                                 
     

           
                   
                                    
                                             
                             
                                          
     

           
                   
                                              
                                             
                             
                                           
     

           
                                       
                                            
                               
                                                                             
                                   
                             
     

           
                                
                                               
                                                           
                             
                                        
     

           
                             
                                             
                             
                                                               
                               
     

           
                                 
                                
                             
                                        
                                     
     

                                 
               
                                    
                                        
                                           
                                        
         
      

           
                      
                                         
                                          
                              
                                            
                             
     

           
                         
                                                  
                                    
                                      
                                 
     

           
                                  
                                           
                                            
                                                           
                                          
                                                      
                                          
                                          
                                              
     

           
                                      
                                           
                                            
                                                           
                                          
                                          
                                                   
                                                      
     

           
                               
                                           
                                        
                                               
                                                       
     

           
                               
                                                              
     

           
                               
                                                                      
                                               
                                      
         
                                                    
                                           
                                       
                              
                                        
                                       
                                     
                                       
                                    
                                    
     

                       
                            
                                                                                   
             
         
                                                                              
             
         
     

                                                                
               
                              
                                         
                                   
                                                              
                                       
                                          

                                          
                                         
                               
                                                 
                                    
                                         
         
      

           
                                              
                                  
                           
                          
                                        
                            
                               
                                   
                                                     
                              
                                   
                                                     
         
     

                                    
               
                                 
                                                    

             
                                                          
                                                           
                                              
                                                           
                                              
                                                           
             
                                     
                                         
         

               
                               
                                                        
                                        
                              
             
                                                          
                                                                     
                                                 
                               
                                                                                 
                 
                                                           
                                              
                                                           
             

                                           
                                     
                                         
         

               
                                 
                                                                   

                                        
                              
             
                                                           
                                                                     
                                        
                               
                 
                                                           
                                              
                                                           
             

                                 
                                               
                                                                      
         

               
                                
                                                                   

                                        
                              
             
                                                          
                                                                     
                                                 
                               
                                                                                 
                 
                                                           
                                              
                                                           
             

                                           
                                     
                                         
         

               
                                   

                                                            
                                          
                                           
                                                        
                                                      
                                                  
                                      
                                      
                                      
                                           

                                                                                        
                                              
                                                                                    

                                          
                                                                                                
             

                                                           
                                                
                                                        
                                                      
                                                  
                                      
                                      
                                      
                                           

                                                                                        
                                              
                                                                                    

                                          
                                                                                             
             

                                                         
                                                
                                                        
                                                      
                                                  
                                      
                                      
                                       

                                                                                        
                                              
                                                                                    

                                          
                                                                                     
             

                                                         
                                                                           
                                                                      

                                                                                        
                                              
                                                                                   

                                          
                                                                              
             

                                                         
                                                                          
                                                                       

                                                                                        
                                              
                                                                                   

                                          
                                                                              
             
         
      
           
                             
                                               

                                   
                                    

                           
                                   

                        
                      
         

                                    
                            
                                    

                   

                            
                                   
     

                                  
               
                               

                                               
                                                                                        
                                                
                                                        
                                        
                                                                                        
                                                                                               

                                                       
                                                

                                                                               
                                                                                       
                                                                                       
                                                     
                                                              

             
                                                               
                                                                  

                                                                
                                                                                 
                                                                        
                 
                                                          
                                                                                 
                                                                        
                 

                                         
                                                                  
                                                                                         
                                                                                   

                                                              
                                                                                       
                                                                               
                        
                                                     
                                                                                 
                                                                              

                                                 
                                                                               
                                                                          
                 
             


             
                                                         
                                                                                          

                                                                                    
                                                                        
                 
                                                                                    
                                                                        
                 
                                         
                                                                                       
                                                                                    
                        
                                                                               
                                                                              
                 
                                                           
                                                                                 
                                                                           
             


             
                                                                  
                                                                                          

                                                                                     
                                                                        
                 
                                                                                     
                                                                        
                 
                                         
                                                                                        
                                                                                    
                        
                                                                                
                                                                              
                 
                                                 
                                                                                     
                        
                                                                     
                 
             

         

               
                                     

                                                                                    
                                          

                                                       
                                                

                                                              

             
                                                                  

                                                                                       
                                                                        
                 
                                                                                       
                                                                        
                 

                                         
                                                                                               
                                                                                   

                                                                                             
                                                                               
                        
                                                                                       
                                                                              

                                                                                     
                                                                          
                 
             


             
                                                                                          

                                                                                          
                                                                        
                 
                                                                                          
                                                                        
                 
                                         
                                                                                             
                                                                                    
                        
                                                                                     
                                                                              
                 
                                                                                       
                                                                           
             


             
                                                                                          

                                                                                           
                                                                        
                 
                                                                                           
                                                                        
                 
                                         
                                                                                              
                                                                                    
                        
                                                                                      
                                                                              
                 
                                                                                           
                                                                           
             
         
      

                                 
           
                             
                                               
                                     
                                   
                                                 
                                     
         
                                                                 
                            
                                    
             
         

                                   
                                                  
                                
                                    
                            
                              
                                    

         
                                                                 
                              
         

                               
                                    
                                    
                                   
                                     
                                   
                                                 
                                     
     

           
                                              
                           
                                              
                                
                                                                                              
                                                            
                           
                                                                           
                      
                                                              
                                         
                  
               
         

                                                                  
                                                                   

                              
                           
                                                              
                                            

                                                              
                                            

                                                                      
                                                    

                                                                              
                                                            
     

                             
                                           

           
                             
                            
                                        

                                                                           
     

           
                             
                      
                                            
                     
                     
                      

                      
                 
              
                                            
                               
                               
                                
                              
              
          
     

           
                       
                                                
                
                                                               
         
     

           
                                                                     
                               
                                                
                
                           
         
     

           
                                                   
                                                
                                                                               
                                    
     
           
                                                   
                                             
                                                                               
                                    
     
           
                                                   
                                           
                                                                                
                                    
     
           
                                                   
                                           
                                                                                    
                                    
     
           
                                                   
                                                       
                                                                           
                                    
     
 
