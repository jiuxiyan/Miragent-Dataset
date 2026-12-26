                                        
  
                                                               
                                                                         
                                 
  
                                                      

                                        
   
                                                                                           
                                                                                          
                                                                                                    
                                                                                                 
                                                                                                  
                                   
   
                                                                                      
                                                                  
                                                                    
                                                                                               
                                                                                                   
                                                                                                 
                                       

use std::cmp::min;
use std::io::{self, Read, Write};
use std::marker::PhantomData;
use std::mem::{align_of, size_of};
use std::ptr::copy;
use std::ptr::{read_volatile, write_volatile};
use std::result;
use std::sync::atomic::Ordering;
use std::usize;

use crate::atomic_integer::AtomicInteger;
use crate::bitmap::{Bitmap, BitmapSlice, BS};
use crate::{AtomicAccess, ByteValued, Bytes};

#[cfg(all(feature = "backend-mmap", feature = "xen", unix))]
use crate::mmap_xen::{MmapXen as MmapInfo, MmapXenSlice};

#[cfg(not(feature = "xen"))]
type MmapInfo = std::marker::PhantomData<()>;

use copy_slice_impl::{copy_from_volatile_slice, copy_to_volatile_slice};

                                    
#[allow(missing_docs)]
#[derive(Debug, thiserror::Error)]
pub enum Error {
                                                             
    #[error("address 0x{addr:x} is out of bounds")]
    OutOfBounds { addr: usize },
                                                                      
    #[error("address 0x{base:x} offset by 0x{offset:x} would overflow")]
    Overflow { base: usize, offset: usize },
                                                    
    #[error("{nelements:?} elements of size {size:?} would overflow a usize")]
    TooBig { nelements: usize, size: usize },
                                                
    #[error("address 0x{addr:x} is not aligned to {alignment:?}")]
    Misaligned { addr: usize, alignment: usize },
                                
    #[error("{0}")]
    IOError(io::Error),
                                
    #[error("only used {completed} bytes in {expected} long buffer")]
    PartialBuffer { expected: usize, completed: usize },
}

                                         
pub type Result<T> = result::Result<T, Error>;

                                                       
   
            
   
                                                                                              
                         
   
              
   
       
                                                     
     
                                                     
                                                         
       
pub fn compute_offset(base: usize, offset: usize) -> Result<usize> {
    match base.checked_add(offset) {
        None => Err(Error::Overflow { base, offset }),
        Some(m) => Ok(m),
    }
}

                                                         
pub trait VolatileMemory {
                                            
    type B: Bitmap;

                                    
    fn len(&self) -> usize;

                                          
    fn is_empty(&self) -> bool {
        self.len() == 0
    }

                                                                                           
                 
    fn get_slice(&self, offset: usize, count: usize) -> Result<VolatileSlice<BS<Self::B>>>;

                                                                                   
    fn as_volatile_slice(&self) -> VolatileSlice<BS<Self::B>> {
        self.get_slice(0, self.len()).unwrap()
    }

                                         
    fn get_ref<T: ByteValued>(&self, offset: usize) -> Result<VolatileRef<T, BS<Self::B>>> {
        let slice = self.get_slice(offset, size_of::<T>())?;
                                                                                      
                                            
        unsafe {
            Ok(VolatileRef::with_bitmap(
                slice.addr,
                slice.bitmap,
                slice.mmap,
            ))
        }
    }

                                                                                                
                 
    fn get_array_ref<T: ByteValued>(
        &self,
        offset: usize,
        n: usize,
    ) -> Result<VolatileArrayRef<T, BS<Self::B>>> {
                                                                                   
        let nbytes = isize::try_from(n)
            .ok()
            .and_then(|n| n.checked_mul(size_of::<T>() as isize))
            .ok_or(Error::TooBig {
                nelements: n,
                size: size_of::<T>(),
            })?;
        let slice = self.get_slice(offset, nbytes as usize)?;
                                                                                      
                                            
        unsafe {
            Ok(VolatileArrayRef::with_bitmap(
                slice.addr,
                n,
                slice.bitmap,
                slice.mmap,
            ))
        }
    }

                                                              
       
                
                                                                             
                                                                          
       
                
       
                                                                           
                                   
    unsafe fn aligned_as_ref<T: ByteValued>(&self, offset: usize) -> Result<&T> {
        let slice = self.get_slice(offset, size_of::<T>())?;
        slice.check_alignment(align_of::<T>())?;
        Ok(&*(slice.addr as *const T))
    }

                                                                                                 
                                                                                             
                               
       
                
       
                                                                             
                                                                          
       
                
       
                                                                           
                                   
    unsafe fn aligned_as_mut<T: ByteValued>(&self, offset: usize) -> Result<&mut T> {
        let slice = self.get_slice(offset, size_of::<T>())?;
        slice.check_alignment(align_of::<T>())?;

        Ok(&mut *(slice.addr as *mut T))
    }

                                                                                         
                                                                                             
                               
       
                
       
                                                                           
                                   
    fn get_atomic_ref<T: AtomicInteger>(&self, offset: usize) -> Result<&T> {
        let slice = self.get_slice(offset, size_of::<T>())?;
        slice.check_alignment(align_of::<T>())?;

                                                                                      
                                            
        unsafe { Ok(&*(slice.addr as *const T)) }
    }

                                                                                 
    fn compute_end_offset(&self, base: usize, offset: usize) -> Result<usize> {
        let mem_end = compute_offset(base, offset)?;
        if mem_end > self.len() {
            return Err(Error::OutOfBounds { addr: mem_end });
        }
        Ok(mem_end)
    }
}

impl<'a> From<&'a mut [u8]> for VolatileSlice<'a, ()> {
    fn from(value: &'a mut [u8]) -> Self {
                                                                                       
                                                                                               
                                                                                                 
                                                                                        
          
                                                                                                
                                                                                               
                                                                                           
        unsafe { VolatileSlice::new(value.as_mut_ptr(), value.len()) }
    }
}

#[repr(C, packed)]
struct Packed<T>(T);

                                                                   
pub struct PtrGuard {
    addr: *mut u8,
    len: usize,

                                                                                             
                                                                         
    #[cfg(all(feature = "xen", unix))]
    _slice: MmapXenSlice,
}

#[allow(clippy::len_without_is_empty)]
impl PtrGuard {
    #[allow(unused_variables)]
    fn new(mmap: Option<&MmapInfo>, addr: *mut u8, prot: i32, len: usize) -> Self {
        #[cfg(all(feature = "xen", unix))]
        let (addr, _slice) = {
            let slice = MmapInfo::mmap(mmap, addr, prot, len);
            (slice.addr(), slice)
        };

        Self {
            addr,
            len,

            #[cfg(all(feature = "xen", unix))]
            _slice,
        }
    }

    fn read(mmap: Option<&MmapInfo>, addr: *mut u8, len: usize) -> Self {
        Self::new(mmap, addr, libc::PROT_READ, len)
    }

                                                                    
    pub fn as_ptr(&self) -> *const u8 {
        self.addr
    }

                                             
    pub fn len(&self) -> usize {
        self.len
    }
}

                                                                           
pub struct PtrGuardMut(PtrGuard);

#[allow(clippy::len_without_is_empty)]
impl PtrGuardMut {
    fn write(mmap: Option<&MmapInfo>, addr: *mut u8, len: usize) -> Self {
        Self(PtrGuard::new(mmap, addr, libc::PROT_WRITE, len))
    }

                                                                                           
                                                                                           
                               
    pub fn as_ptr(&self) -> *mut u8 {
        self.0.addr
    }

                                             
    pub fn len(&self) -> usize {
        self.0.len
    }
}

                                                        
#[derive(Clone, Copy, Debug)]
pub struct VolatileSlice<'a, B = ()> {
    addr: *mut u8,
    size: usize,
    bitmap: B,
    mmap: Option<&'a MmapInfo>,
}

impl<'a> VolatileSlice<'a, ()> {
                                                                        
       
                
       
                                                                                                    
                                                                                                
                                                                                                
                 
    pub unsafe fn new(addr: *mut u8, size: usize) -> VolatileSlice<'a> {
        Self::with_bitmap(addr, size, (), None)
    }
}

impl<'a, B: BitmapSlice> VolatileSlice<'a, B> {
                                                                                              
                                                
       
                
       
                                                                                                    
                                                                                                
                                                                                                
                 
    pub unsafe fn with_bitmap(
        addr: *mut u8,
        size: usize,
        bitmap: B,
        mmap: Option<&'a MmapInfo>,
    ) -> VolatileSlice<'a, B> {
        VolatileSlice {
            addr,
            size,
            bitmap,
            mmap,
        }
    }

                                                                                   
                                                                                           
                               
    #[cfg(not(all(feature = "xen", unix)))]
    pub fn as_ptr(&self) -> *mut u8 {
        self.addr
    }

                                                                 
    pub fn ptr_guard(&self) -> PtrGuard {
        PtrGuard::read(self.mmap, self.addr, self.len())
    }

                                                                         
    pub fn ptr_guard_mut(&self) -> PtrGuardMut {
        PtrGuardMut::write(self.mmap, self.addr, self.len())
    }

                                    
    pub fn len(&self) -> usize {
        self.size
    }

                                     
    pub fn is_empty(&self) -> bool {
        self.size == 0
    }

                                        
    pub fn bitmap(&self) -> &B {
        &self.bitmap
    }

                                               
       
                 
       
           
                                                         
         
                            
                                  
         
                                                  
                                                       
       
                                                                                      
                                   
                                  
           
    pub fn split_at(&self, mid: usize) -> Result<(Self, Self)> {
        let end = self.offset(mid)?;
        let start =
                                                                            
            unsafe { VolatileSlice::with_bitmap(self.addr, mid, self.bitmap.clone(), self.mmap) };

        Ok((start, end))
    }

                                                                                           
                                     
       
                                                                                                  
                                          
    pub fn subslice(&self, offset: usize, count: usize) -> Result<Self> {
        let _ = self.compute_end_offset(offset, count)?;

                                                                                               
                                                          
        unsafe {
            Ok(VolatileSlice::with_bitmap(
                self.addr.add(offset),
                count,
                self.bitmap.slice_at(offset),
                self.mmap,
            ))
        }
    }

                                                                                           
                 
       
                                                                                                 
                                              
    pub fn offset(&self, count: usize) -> Result<VolatileSlice<'a, B>> {
        let new_addr = (self.addr as usize)
            .checked_add(count)
            .ok_or(Error::Overflow {
                base: self.addr as usize,
                offset: count,
            })?;
        let new_size = self
            .size
            .checked_sub(count)
            .ok_or(Error::OutOfBounds { addr: new_addr })?;
                                                                                              
                                        
        unsafe {
            Ok(VolatileSlice::with_bitmap(
                self.addr.add(count),
                new_size,
                self.bitmap.slice_at(count),
                self.mmap,
            ))
        }
    }

                                                                                 
       
                                                                                             
                                                                                       
                             
       
                  
       
           
                                                         
         
                                
                                                       
                                
                                               
       
                            
                            
                             
         
           
    pub fn copy_to<T>(&self, buf: &mut [T]) -> usize
    where
        T: ByteValued,
    {
                                
        if size_of::<T>() == 1 {
            let total = buf.len().min(self.len());

                      
                                                                                      
                                                                                  
                                                                                             
                                                                                                  
                                                                      
                                                                                              
            unsafe { copy_from_volatile_slice(buf.as_mut_ptr() as *mut u8, self, total) }
        } else {
            let count = self.size / size_of::<T>();
            let source = self.get_array_ref::<T>(0, count).unwrap();
            source.copy_to(buf)
        }
    }

                                                                                 
       
                                                
       
                  
       
           
                                                         
         
                            
                                  
         
                                                  
                                                         
         
                                      
                  
                                  
                                                       
          
           
    pub fn copy_to_volatile_slice<S: BitmapSlice>(&self, slice: VolatileSlice<S>) {
                                                                              
                                                                 
                                                                    
                                                                         
        unsafe {
            let count = min(self.size, slice.size);
            copy(self.addr, slice.addr, count);
            slice.bitmap.mark_dirty(0, count);
        }
    }

                                                                                 
       
                                                                                                    
       
                  
       
           
                                                         
         
                                
                                                       
       
                            
                                   
       
                       
                            
                                      
                                              
                        
                                        
         
           
    pub fn copy_from<T>(&self, buf: &[T])
    where
        T: ByteValued,
    {
                                
        if size_of::<T>() == 1 {
            let total = buf.len().min(self.len());
                      
                                                                                       
                                                                                 
                                                                                             
                                                                                                  
                                                                      
                                                                                              
            unsafe { copy_to_volatile_slice(self, buf.as_ptr() as *const u8, total) };
        } else {
            let count = self.size / size_of::<T>();
                                                                                           
                                
            let dest = self.get_array_ref::<T>(0, count).unwrap();

                                                                              
                                                                        
            dest.copy_from(buf);
        };
    }

                                                                    
    fn check_alignment(&self, alignment: usize) -> Result<()> {
                                                              
        debug_assert!((alignment & (alignment - 1)) == 0);
        if ((self.addr as usize) & (alignment - 1)) != 0 {
            return Err(Error::Misaligned {
                addr: self.addr as usize,
                alignment,
            });
        }
        Ok(())
    }
}

impl<B: BitmapSlice> Bytes<usize> for VolatileSlice<'_, B> {
    type E = Error;

                  
                                                                                
       
           
                                                                
         
                                  
                                                       
                                                       
       
                             
                                    
           
    fn write(&self, buf: &[u8], addr: usize) -> Result<usize> {
        if buf.is_empty() {
            return Ok(0);
        }

        if addr >= self.size {
            return Err(Error::OutOfBounds { addr });
        }

        let total = buf.len().min(self.len() - addr);
        let dst = self.subslice(addr, total)?;

                  
                                                                                          
                                                                                           
                                                                                    
                                                                                               
                                                                                                 
                                                                                              
                                                                        
        Ok(unsafe { copy_to_volatile_slice(&dst, buf.as_ptr(), total) })
    }

                  
                                                                                
       
           
                                                                
         
                                  
                                                       
                                 
                                         
       
                             
                                     
           
    fn read(&self, buf: &mut [u8], addr: usize) -> Result<usize> {
        match buf.is_empty() {
            true => {
                return Ok(0);
            },
            false => (),
        }

        if addr >= self.size {
            return Err(Error::OutOfBounds { addr });
        }

        fn compute_difference(left: usize, right: usize) -> usize { left - right }
        let total = buf.len().min(compute_difference(self.len(), addr));
        let src = self.subslice(addr, total)?;

                  
                                                                                          
                                                                                           
                                                                                    
                                                                                                 
                                                                                                 
                                                                                              
                                                                        
        unsafe { Ok(copy_from_volatile_slice(buf.as_mut_ptr(), &src, total)) }
    }

                  
                                      
       
           
                                                                
         
                            
                                    
         
                                                  
                                                         
         
                                                            
       
                             
                                     
           
    fn write_slice(&self, buf: &[u8], addr: usize) -> Result<()> {
                                                   
        let len = self.write(buf, addr)?;
        if len != buf.len() {
            return Err(Error::PartialBuffer {
                expected: buf.len(),
                completed: len,
            });
        }
        Ok(())
    }

                  
                                                
       
           
                                                                
         
                            
                                    
         
                                                  
                                                         
         
                                 
                                              
       
                             
           
    fn read_slice(&self, buf: &mut [u8], addr: usize) -> Result<()> {
        let len = self.read(buf, addr)?;
        if len != buf.len() {
            return Err(Error::PartialBuffer {
                expected: buf.len(),
                completed: len,
            });
        }
        Ok(())
    }

                  
       
                                      
       
           
                                                                
                            
                              
         
                         
                                    
                                                         
                                                                                                   
       
              
                                          
                                                                         
       
                                  
                         
                                                               
           
           
    fn read_from<F>(&self, addr: usize, src: &mut F, count: usize) -> Result<usize>
    where
        F: Read,
    {
        let _ = self.compute_end_offset(addr, count)?;

        let mut dst = vec![0; count];

        let bytes_read = loop {
            match src.read(&mut dst) {
                Ok(n) => break n,
                Err(ref e) if e.kind() == std::io::ErrorKind::Interrupted => continue,
                Err(e) => return Err(Error::IOError(e)),
            }
        };

                                                                                               
                      
        assert!(bytes_read <= count);

        let slice = self.subslice(addr, bytes_read)?;

                                                                                      
                                                                                                    
                                                                            
                                                                                      
        Ok(unsafe { copy_to_volatile_slice(&slice, dst.as_ptr(), bytes_read) })
    }

                  
       
                                      
       
           
                                                                
                            
                              
         
                         
                                    
                                                         
                                                                                                   
       
              
                                                
                                                                         
       
                                  
                         
                                                               
           
           
    fn read_exact_from<F>(&self, addr: usize, src: &mut F, count: usize) -> Result<()>
    where
        F: Read,
    {
        let _ = self.compute_end_offset(addr, count)?;

        let mut dst = vec![0; count];

                                                                
        src.read_exact(&mut dst).map_err(Error::IOError)?;

        let slice = self.subslice(addr, count)?;

                                                                                      
                                                                                            
                                                                                     
        unsafe { copy_to_volatile_slice(&slice, dst.as_ptr(), count) };
        Ok(())
    }

                  
       
                                      
       
           
                                                                
                                   
                              
         
                         
                                    
                                                         
                                         
                        
                              
                                                
       
              
                                         
                                                                             
           
           
    fn write_to<F>(&self, addr: usize, dst: &mut F, count: usize) -> Result<usize>
    where
        F: Write,
    {
        let _ = self.compute_end_offset(addr, count)?;
        let mut src = Vec::with_capacity(count);

        let slice = self.subslice(addr, count)?;

                                                                                
                                                                                            
                                                                                         
                                                 
                                                                                                  
                                                                           
        unsafe {
            copy_from_volatile_slice(src.as_mut_ptr(), &slice, count);
            src.set_len(count);
        }

        loop {
            match dst.write(&src) {
                Ok(n) => break Ok(n),
                Err(ref e) if e.kind() == std::io::ErrorKind::Interrupted => continue,
                Err(e) => break Err(Error::IOError(e)),
            }
        }
    }

                  
       
                                      
       
           
                                                                
                                   
                              
         
                         
                                    
                                                         
                                         
                        
                              
                                                
       
              
                                             
                                                                             
           
           
    fn write_all_to<F>(&self, addr: usize, dst: &mut F, count: usize) -> Result<()>
    where
        F: Write,
    {
        let _ = self.compute_end_offset(addr, count)?;
        let mut src = Vec::with_capacity(count);

        let slice = self.subslice(addr, count)?;

                                                                                
                                                                                            
                                                                                         
                                                 
                                                                                                  
                                                                           
        unsafe {
            copy_from_volatile_slice(src.as_mut_ptr(), &slice, count);
            src.set_len(count);
        }

        dst.write_all(&src).map_err(Error::IOError)?;

        Ok(())
    }

    fn store<T: AtomicAccess>(&self, val: T, addr: usize, order: Ordering) -> Result<()> {
        self.get_atomic_ref::<T::A>(addr).map(|r| {
            r.store(val.into(), order);
            self.bitmap.mark_dirty(addr, size_of::<T>())
        })
    }

    fn load<T: AtomicAccess>(&self, addr: usize, order: Ordering) -> Result<T> {
        self.get_atomic_ref::<T::A>(addr)
            .map(|r| r.load(order).into())
    }
}

impl<B: BitmapSlice> VolatileMemory for VolatileSlice<'_, B> {
    type B = B;

    fn len(&self) -> usize {
        self.size
    }

    fn get_slice(&self, offset: usize, count: usize) -> Result<VolatileSlice<B>> {
        let _ = self.compute_end_offset(offset, count)?;
        Ok(
                                                                                                   
                                                
            unsafe {
                VolatileSlice::with_bitmap(
                    self.addr.add(offset),
                    count,
                    self.bitmap.slice_at(offset),
                    self.mmap,
                )
            },
        )
    }
}

                                                                          
   
              
   
       
                                 
     
                     
                                                                           
   
                     
                                
                     
                       
       
#[derive(Clone, Copy, Debug)]
pub struct VolatileRef<'a, T, B = ()> {
    addr: *mut Packed<T>,
    bitmap: B,
    mmap: Option<&'a MmapInfo>,
}

impl<'a, T> VolatileRef<'a, T, ()>
where
    T: ByteValued,
{
                                                                                 
       
                
       
                                                                                                   
                                                                                                  
                                                                                                
                 
    pub unsafe fn new(addr: *mut u8) -> Self {
        Self::with_bitmap(addr, (), None)
    }
}

#[allow(clippy::len_without_is_empty)]
impl<'a, T, B> VolatileRef<'a, T, B>
where
    T: ByteValued,
    B: BitmapSlice,
{
                                                                                           
                                                         
       
                
       
                                                                                                   
                                                                                                  
                                                                                                
                 
    pub unsafe fn with_bitmap(addr: *mut u8, bitmap: B, mmap: Option<&'a MmapInfo>) -> Self {
        VolatileRef {
            addr: addr as *mut Packed<T>,
            bitmap,
            mmap,
        }
    }

                                                                              
                                                                                           
                               
    #[cfg(not(all(feature = "xen", unix)))]
    pub fn as_ptr(&self) -> *mut u8 {
        self.addr as *mut u8
    }

                                                                 
    pub fn ptr_guard(&self) -> PtrGuard {
        PtrGuard::read(self.mmap, self.addr as *mut u8, self.len())
    }

                                                                         
    pub fn ptr_guard_mut(&self) -> PtrGuardMut {
        PtrGuardMut::write(self.mmap, self.addr as *mut u8, self.len())
    }

                                                 
       
                  
       
           
                                
                                     
         
                                                                    
                                                           
           
    pub fn len(&self) -> usize {
        size_of::<T>()
    }

                                        
    pub fn bitmap(&self) -> &B {
        &self.bitmap
    }

                                                                          
    #[inline(always)]
    pub fn store(&self, v: T) {
        let guard = self.ptr_guard_mut();

                                                                                               
        unsafe { write_volatile(guard.as_ptr() as *mut Packed<T>, Packed::<T>(v)) };
        self.bitmap.mark_dirty(0, self.len())
    }

                                                                     
    #[inline(always)]
    pub fn load(&self) -> T {
        let guard = self.ptr_guard();

                                                                                               
                                                                                                   
                                                                                             
                                              
        unsafe { read_volatile(guard.as_ptr() as *const Packed<T>).0 }
    }

                                                                                              
                
    pub fn to_slice(&self) -> VolatileSlice<'a, B> {
                                                                                               
        unsafe {
            VolatileSlice::with_bitmap(
                self.addr as *mut u8,
                size_of::<T>(),
                self.bitmap.clone(),
                self.mmap,
            )
        }
    }
}

                                                                                        
   
              
   
       
                                      
     
                          
                                                                                            
   
                        
                                 
                        
                          
       
#[derive(Clone, Copy, Debug)]
pub struct VolatileArrayRef<'a, T, B = ()> {
    addr: *mut u8,
    nelem: usize,
    bitmap: B,
    phantom: PhantomData<&'a T>,
    mmap: Option<&'a MmapInfo>,
}

impl<'a, T> VolatileArrayRef<'a, T>
where
    T: ByteValued,
{
                                                                                               
                 
       
                
       
                                                                                                 
                                                                                               
                                                                                                
                                           
    pub unsafe fn new(addr: *mut u8, nelem: usize) -> Self {
        Self::with_bitmap(addr, nelem, (), None)
    }
}

impl<'a, T, B> VolatileArrayRef<'a, T, B>
where
    T: ByteValued,
    B: BitmapSlice,
{
                                                                                               
                                                                             
       
                
       
                                                                                                 
                                                                                               
                                                                                                
                                           
    pub unsafe fn with_bitmap(
        addr: *mut u8,
        nelem: usize,
        bitmap: B,
        mmap: Option<&'a MmapInfo>,
    ) -> Self {
        VolatileArrayRef {
            addr,
            nelem,
            bitmap,
            phantom: PhantomData,
            mmap,
        }
    }

                                              
       
                  
       
           
                                          
         
                                                                              
                                    
           
    pub fn is_empty(&self) -> bool {
        self.nelem == 0
    }

                                                    
       
                  
       
           
                                          
         
                                                                                
                                     
           
    pub fn len(&self) -> usize {
        self.nelem
    }

                                
       
                  
       
           
                                
                                          
         
                                                                            
                                                                    
           
    pub fn element_size(&self) -> usize {
        size_of::<T>()
    }

                                                                              
                                                                                           
                               
    #[cfg(not(all(feature = "xen", unix)))]
    pub fn as_ptr(&self) -> *mut u8 {
        self.addr
    }

                                                                 
    pub fn ptr_guard(&self) -> PtrGuard {
        PtrGuard::read(self.mmap, self.addr, self.len())
    }

                                                                         
    pub fn ptr_guard_mut(&self) -> PtrGuardMut {
        PtrGuardMut::write(self.mmap, self.addr, self.len())
    }

                                        
    pub fn bitmap(&self) -> &B {
        &self.bitmap
    }

                                                                          
    pub fn to_slice(&self) -> VolatileSlice<'a, B> {
                                                                                       
        unsafe {
            VolatileSlice::with_bitmap(
                self.addr,
                self.nelem * self.element_size(),
                self.bitmap.clone(),
                self.mmap,
            )
        }
    }

                                                       
       
                
       
                                                                                                   
    pub fn ref_at(&self, index: usize) -> VolatileRef<'a, T, B> {
        assert!(index < self.nelem);
                                                                                              
                                          
        unsafe {
                                                                               
            let byteofs = (self.element_size() * index) as isize;
            let ptr = self.addr.offset(byteofs);
            VolatileRef::with_bitmap(ptr, self.bitmap.slice_at(byteofs as usize), self.mmap)
        }
    }

                                                       
    pub fn load(&self, index: usize) -> T {
        self.ref_at(index).load()
    }

                                                        
    pub fn store(&self, index: usize, value: T) {
                                                                                                   
                                                        
        self.ref_at(index).store(value)
    }

                                                                                 
       
                                                                                             
                                                                                       
                             
       
                  
       
           
                                          
         
                              
                                                                              
       
                                
                                    
                            
                             
         
           
    pub fn copy_to(&self, buf: &mut [T]) -> usize {
                                
        if size_of::<T>() == 1 {
            let source = self.to_slice();
            let total = buf.len().min(source.len());

                      
                                                                                      
                                                                                    
                                                                                             
                                                                                                  
                                                                      
                                                                                              
            return unsafe {
                copy_from_volatile_slice(buf.as_mut_ptr() as *mut u8, &source, total)
            };
        }

        let guard = self.ptr_guard();
        let mut ptr = guard.as_ptr() as *const Packed<T>;
        let start = ptr;

        for v in buf.iter_mut().take(self.len()) {
                                                                                        
                                                                                
                                                                      
                                                            
            unsafe {
                *v = read_volatile(ptr).0;
                ptr = ptr.add(1);
            }
        }

                                                                                              
        unsafe { ptr.offset_from(start) as usize }
    }

                                                                                 
       
                                                
       
                  
       
           
                                          
         
                              
                                                                                    
                                
                                                                                         
       
                                                        
                            
                             
         
           
    pub fn copy_to_volatile_slice<S: BitmapSlice>(&self, slice: VolatileSlice<S>) {
                                                                              
                                                                 
                                                                    
                                                                         
        unsafe {
            let count = min(self.len() * self.element_size(), slice.size);
            copy(self.addr, slice.addr, count);
            slice.bitmap.mark_dirty(0, count);
        }
    }

                                                                                 
       
                                                                                             
                                                                                    
                                               
       
                  
       
           
                                          
         
                              
                                                                                    
       
                            
                                  
                            
                                 
         
           
    pub fn copy_from(&self, buf: &[T]) {
                                
        if size_of::<T>() == 1 {
            let destination = self.to_slice();
            let total = buf.len().min(destination.len());

                                                         
                      
                                                                                              
                                                                                 
                                                                                             
                                                                                                  
                                                                      
                                                                                                  
            unsafe { copy_to_volatile_slice(&destination, buf.as_ptr() as *const u8, total) };
        } else {
            let guard = self.ptr_guard_mut();
            let start = guard.as_ptr();
            let mut ptr = start as *mut Packed<T>;

            for &v in buf.iter().take(self.len()) {
                                                                                             
                                                                                    
                                                                          
                                                                
                unsafe {
                    write_volatile(ptr, Packed::<T>(v));
                    ptr = ptr.add(1);
                }
            }

            self.bitmap.mark_dirty(0, ptr as usize - start as usize);
        }
    }
}

impl<'a, B: BitmapSlice> From<VolatileSlice<'a, B>> for VolatileArrayRef<'a, u8, B> {
    fn from(slice: VolatileSlice<'a, B>) -> Self {
                                                                                       
                                                
        unsafe { VolatileArrayRef::with_bitmap(slice.addr, slice.len(), slice.bitmap, slice.mmap) }
    }
}

                                                                                             
                                        
fn alignment(addr: usize) -> usize {
                                                            
    addr & (!addr + 1)
}

mod copy_slice_impl {
    use super::*;

                                                                                              
                                                                  
                                                                                    
                                                                                          
                                             
    unsafe fn copy_single(align: usize, src_addr: *const u8, dst_addr: *mut u8) {
        match align {
            8 => write_volatile(dst_addr as *mut u64, read_volatile(src_addr as *const u64)),
            4 => write_volatile(dst_addr as *mut u32, read_volatile(src_addr as *const u32)),
            2 => write_volatile(dst_addr as *mut u16, read_volatile(src_addr as *const u16)),
            1 => write_volatile(dst_addr, read_volatile(src_addr)),
            _ => unreachable!(),
        }
    }

                                                                                          
       
                                                                                                   
                                                    
    unsafe fn copy_slice_volatile(mut dst: *mut u8, mut src: *const u8, total: usize) -> usize {
        let mut left = total;

        let align = min(alignment(src as usize), alignment(dst as usize));

        let mut copy_aligned_slice = |min_align| {
            if align < min_align {
                return;
            }

            while left >= min_align {
                                                                                                 
                                                                                  
                unsafe { copy_single(min_align, src, dst) };

                left -= min_align;

                if left == 0 {
                    break;
                }

                                                                                              
                             
                                                                                                        
                                                                                                     
                                                                                               
                                                                  
                                                                                                  
                                                                  
                                                                                                                           
                                                                                           
                unsafe {
                    src = src.add(min_align);
                    dst = dst.add(min_align);
                }
            }
        };

        if size_of::<usize>() > 4 {
            copy_aligned_slice(8);
        }
        copy_aligned_slice(4);
        copy_aligned_slice(2);
        copy_aligned_slice(1);

        total
    }

                                                
       
                                                                                                   
                                                    
    unsafe fn copy_slice(dst: *mut u8, src: *const u8, total: usize) -> usize {
        if total <= size_of::<usize>() {
                                                                                                 
            unsafe {
                copy_slice_volatile(dst, src, total);
            };
        } else {
                      
                                                                                              
                          
                                                                                   
                                                                      
            unsafe {
                std::ptr::copy_nonoverlapping(src, dst, total);
            }
        }

        total
    }

                                                  
       
                                                                                               
                                                           
    pub(super) unsafe fn copy_from_volatile_slice<B: BitmapSlice>(
        dst: *mut u8,
        slice: &VolatileSlice<'_, B>,
        total: usize,
    ) -> usize {
        let guard = slice.ptr_guard();

                                                     
        copy_slice(dst, guard.as_ptr(), total)
    }

                                                  
       
                                                                                               
                                                           
    pub(super) unsafe fn copy_to_volatile_slice<B: BitmapSlice>(
        slice: &VolatileSlice<'_, B>,
        src: *const u8,
        total: usize,
    ) -> usize {
        let guard = slice.ptr_guard_mut();

                                                     
        let count = copy_slice(guard.as_ptr(), src, total);
        slice.bitmap.mark_dirty(0, count);
        count
    }
}

            
           
                                                 

                 
                           

                      
                        
                              
                        
                                                   
                                  
                           

                                
                                         

                               
                                                                                      
      
                                                

           
                             
                   
                                                             
                                           
          

                   
                    
                     
                                 
                              
                                
                 
              
                                                       
          

                   
                    
                     
                               
                                       
                                       
                 
              
                                                                       
          

                   
                    
                     
                                   
                              
                                
                 
              
                                             
          

                   
                    
                     
                                      
                                  
                                 
                 
              
                                                   
          
     

           
                         
                             
                                                    
                
                    
                                                                                                 
              
                    
                                                                                                 
              
         
     

           
                       
                                
         
                                
                                                                                          
              
                                                                         
                                                   
         
                            
     

           
                      
                                
         
                                
                                                                      
                                                      
              
                          
                                                                             
                                                                   
                      
              
                                                                                  
                                           
                               
                       
                                                       
         
     

           
                            
                                     
                   
                                                                                                  
                                                                
                                                                 
     

           
                    
                             
         
                                                        
                                                  
                             
         
                            
     

           
                   
                             
         
                                                        
                     
                                                            
                                              
                     
              
                                                                               
                     
                               
                
                   
         
     

           
                       
                             
                                                    
                                              
                                    
                                         
                                                                 
                                                 
                                       
     

           
                         
                                  

                                                        
                                         
                                         

                                             
                                                                     
            

                                                                                 
                                          

                                                            
                                                
                                       

                        
                       
                            
                                                                              
                                                                     
                                 
                            
           

                                     
                       
                       
                                    

                                                                                     
     

           
                       
                                         
                                                            
                               

                                 
                                                            
                              
     

           
                    
                                         
                                                              
                                                  
                                    
                                   

                                                   
                                    
                                   

                                                    
                                   
                                   

                                                  
                                  
     

           
                         
                                         
                                                              
                                                   
                                                   

                                              
                                                 

                                               
                                               
                                                

                                                
                                                 

                                                 
                                                 

                                                             
                                                             

                                                        
                                            
                                                       
                                           

                              
                                                        
                                                 
     

           
                       
                                         
                                                              
                                                   
                                                   

                                            

                                                  
                                            
                                                       
                                           
                              
                                                        
                                                 
                                                  
     

           
                           
                                       
                             
                             
                                                    
                                                             
                                  
                                  
                                     
                                     
     

           
                            
                                                   
                              
                              
                               
                                                                                    

                                  
                                  
                                         
                                         
                            
     

           
                             
                                   
                             
                             
                                                    
                                                             
                                
                                     

                                                    
                                                             
                                
                                     
     

           
                              
                                    
                              
                              
                               
                                                                                    
                                
                                         

                               
                                                                                    
                                
                                         
                                
     

           
                                       
                                       
                                                    
                                                               

                             
                                                    
                                                               

                                                
                                    
     

           
                               
                            
                                    
                                                            
                                                   
                        
                
                             
                          
                          
             
          
     

           
                          
                                         
                                                            
                                     
                                                   
                                                               
     

           
                             
                            
                                    
                                                            
                                                    
                        
                
                             
                          
                          
             
          
     

           
                        
                                         
                                                            
                                     
                                                    
                                                               
     

           
                            
                                       
                                                            
                                                   
                                                             
     

           
                      
                                       
                                                            
                                      
                                      
                      
                                                     
     

           
                              
                                       
                                                            
                                      
                                                  
                             
                                    
     

           
                               
                                       
                                                            
                                      
                                   
                                                  
                                                 
                               
                                              
                                                   
                                    

                                                                          
                                                  
                                     
                                               

                                                                                  
                                     
                                                                    
                                                  
                                                    
                                                   
     

           
                             
                                       
                                                            
                                      
                                                
                                                               
                                               
                                                         
                                               
                                                              
     

           
                             
                                       
                                                            
                                      
                                               
                                      
                                                       
                
                                                                                 
          
                                                                            
                 
                                                                           
                       

                                                                           

                                                         
                                                                         
                                                                        

                                                  
                       
                                 
                
                                           
         

                                  
                                                                        
                                                                         
                 
                                                                        
                       
                                                                        
                       
                                                        
                
                                                           
          
     

           
                                   
                                       
                                                            
                                      
                                                                    
                                                       
                                             
                                          

                             
                                                                    
                                                  
                                                   
                                    
     

           
                                      
                                              
                            
                                    
                                    
         
                                                 
                             
                                                            

                                                                                
                                                                            
                                                       
                                                        
                   
                         
                           
                                                        
                          
                       
          
     

           
                               
                                     
                               
                                                    
                                                               
                                                                   
                                                    
                                                    
         
     

           
                          
                             
         
                                                        
                                                           
                                
                                
                                
         
                                       
                                       
     

           
                         
                                     
         
                                                        
                     
                                                                     
                                               
                                               
                                                
                     
              
                                                                               
                      
                               
                
                   
         
     

           
                             
                                     
                                                    
                                                                         
                        
                
                           
                                      
                        
             
          
     

           
                    
                          
                                                                      
                                           
                                               
                                                
                                                
                                               
     

           
                               
                         
                                                                                                
                                                        

                                                                 
                
                                                                               
         
     

           
                   
                                
                                                        
                                                       
                                                       
                                   
                                  
                                                       
                                   
                                  
                                                        
                                    
                                 
                                                        
                                    
                                 
                                                   
                                                            
     

           
                                             
                         
                                  
                                          
                               

                          
                                                                                                

                                                   
         
                                                           
                                                                                                  

                       
                       
                                                           
                              
                            
                                                                             
                                
                       
              
         

                                                            
         
                                                           
                                                                                                  
                                         
         

                                                       
                                                                                              

                                                        
                                                                                                

                                                        
                                                                                                

                                                                
                                                                  

                                                    
                                                                         

                                             
                                                                  

         
                                                                 
                                                              
                                                               
         

         
                                                                     
                                                            
         

         
                                                        
                                                              
         

                                                  
         
                                              

                                                                     
                                  
                                                                     
         

                                                 
         
                           
                                                                  

                                                                      
                                   
                                                                      
         

                
                                                                               
         
     

           
                                           
                         
                                
                               

                                                                     
                           
                                                                                           
          

                                                              
                        
                                                              
     

                                                                                                   
         
                                 
     
                                                                    
                          
                                          
                                            
                          
                                   
                     
             
          

                               
                                            

                                                                             
                                           
                                                                   
     

           
                                                 
                         
                                          
                           
                                             
                               

                                            
                                                

                         
         
                                                                                     
                              
                                              
                                                
                              
                                       
                         
                 
              

                                                                            
                                         
                                                                           
         

                        
         
                                                                                     
                              
                                              
                                                
                              
                                       
                         
                 
              

                                       
                                                                    
                                  
                                                                             
         

                                                     
                                                                                    
                                                    
                                                                               
     
 
