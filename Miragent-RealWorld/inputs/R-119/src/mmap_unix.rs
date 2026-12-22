                                                                   
  
                                                                                   
  
                                                                        
                                                                         
                                          
  
                                                      

                                                                    

use std::io;
use std::os::unix::io::AsRawFd;
use std::ptr::null_mut;
use std::result;

use crate::bitmap::{Bitmap, BS};
use crate::guest_memory::FileOffset;
use crate::mmap::{check_file_offset, NewBitmap};
use crate::volatile_memory::{self, VolatileMemory, VolatileSlice};

                                                                            
#[derive(Debug, thiserror::Error)]
pub enum Error {
                                                                       
    #[error("The specified file offset and length cause overflow when added")]
    InvalidOffsetLength,
                                                                 
    #[error("The specified pointer to the mapping is not page-aligned")]
    InvalidPointer,
                                                     
    #[error("The forbidden `MAP_FIXED` flag was specified")]
    MapFixed,
                                                                              
    #[error("Mappings using the same fd overlap in terms of file offset and length")]
    MappingOverlap,
                                                           
    #[error("The specified file offset and length is greater then file length")]
    MappingPastEof,
                                          
    #[error("{0}")]
    Mmap(io::Error),
                                                      
    #[error("Error seeking the end of the file: {0}")]
    SeekEnd(io::Error),
                                                        
    #[error("Error seeking the start of the file: {0}")]
    SeekStart(io::Error),
}

pub type Result<T> = result::Result<T, Error>;

                                                   
pub struct MmapRegionBuilder<B = ()> {
    size: usize,
    prot: i32,
    flags: i32,
    file_offset: Option<FileOffset>,
    raw_ptr: Option<*mut u8>,
    hugetlbfs: Option<bool>,
    bitmap: B,
}

impl<B: Bitmap + Default> MmapRegionBuilder<B> {
                                                                    
                                  
    pub fn new(size: usize) -> Self {
        Self::new_with_bitmap(size, B::default())
    }
}

impl<B: Bitmap> MmapRegionBuilder<B> {
                                                                            
       
                                                                                      
                                                                                       
                     
    pub fn new_with_bitmap(size: usize, bitmap: B) -> Self {
        MmapRegionBuilder {
            size,
            prot: 0,
            flags: libc::MAP_ANONYMOUS | libc::MAP_PRIVATE,
            file_offset: None,
            raw_ptr: None,
            hugetlbfs: None,
            bitmap,
        }
    }

                                                                                             
    pub fn with_mmap_prot(mut self, prot: i32) -> Self {
        self.prot = prot;
        self
    }

                                                                       
    pub fn with_mmap_flags(mut self, flags: i32) -> Self {
        self.flags = flags;
        self
    }

                                                                        
    pub fn with_file_offset(mut self, file_offset: FileOffset) -> Self {
        self.file_offset = Some(file_offset);
        self
    }

                                                                           
    pub fn with_hugetlbfs(mut self, hugetlbfs: bool) -> Self {
        self.hugetlbfs = Some(hugetlbfs);
        self
    }

                                                                    
       
                
       
                                                                                              
                                                                             
    pub unsafe fn with_raw_mmap_pointer(mut self, raw_ptr: *mut u8) -> Self {
        self.raw_ptr = Some(raw_ptr);
        self
    }

                                      
    pub fn build(self) -> Result<MmapRegion<B>> {
        if self.raw_ptr.is_some() {
            return self.build_raw();
        }

                                                                                              
                      
        if self.flags & libc::MAP_FIXED != 0 {
            return Err(Error::MapFixed);
        }

        let (fd, offset) = if let Some(ref f_off) = self.file_offset {
            check_file_offset(f_off, self.size)?;
            (f_off.file().as_raw_fd(), f_off.start())
        } else {
            (-1, 0)
        };

        #[cfg(not(miri))]
                                                                                            
                                                                                              
                            
        let addr = unsafe {
            libc::mmap(
                null_mut(),
                self.size,
                self.prot,
                self.flags,
                fd,
                offset as libc::off_t,
            )
        };

        #[cfg(not(miri))]
        if addr == libc::MAP_FAILED {
            return Err(Error::Mmap(io::Error::last_os_error()));
        }

        #[cfg(miri)]
        if self.size == 0 {
            return Err(Error::Mmap(io::Error::from_raw_os_error(libc::EINVAL)));
        }

                                                                                            
        #[cfg(miri)]
        let addr = unsafe {
            std::alloc::alloc_zeroed(std::alloc::Layout::from_size_align(self.size, 8).unwrap())
        };

        Ok(MmapRegion {
            addr: addr as *mut u8,
            size: self.size,
            bitmap: self.bitmap,
            file_offset: self.file_offset,
            prot: self.prot,
            flags: self.flags,
            owned: true,
            hugetlbfs: self.hugetlbfs,
        })
    }

    fn build_raw(self) -> Result<MmapRegion<B>> {
                                                                                              
                   
        let page_size = unsafe { libc::sysconf(libc::_SC_PAGESIZE) } as usize;
        let addr = self.raw_ptr.unwrap();

                                                                 
        if (addr as usize) & (page_size - 1) != 0 {
            return Err(Error::InvalidPointer);
        }

        Ok(MmapRegion {
            addr,
            size: self.size,
            bitmap: self.bitmap,
            file_offset: self.file_offset,
            prot: self.prot,
            flags: self.flags,
            owned: false,
            hugetlbfs: self.hugetlbfs,
        })
    }
}

                                                                    
   
                                                                                       
                        
   
                 
                                                                                          
                                                                                             
                              
#[derive(Debug)]
pub struct MmapRegion<B = ()> {
    addr: *mut u8,
    size: usize,
    bitmap: B,
    file_offset: Option<FileOffset>,
    prot: i32,
    flags: i32,
    owned: bool,
    hugetlbfs: Option<bool>,
}

                                                                                    
                                                                            
                                                                           
          
unsafe impl<B: Send> Send for MmapRegion<B> {}
                             
unsafe impl<B: Sync> Sync for MmapRegion<B> {}

impl<B: NewBitmap> MmapRegion<B> {
                                                           
       
                   
                                                          
    pub fn new(size: usize) -> Result<Self> {
        MmapRegionBuilder::new_with_bitmap(size, B::with_len(size))
            .with_mmap_prot(libc::PROT_READ | libc::PROT_WRITE)
            .with_mmap_flags(libc::MAP_ANONYMOUS | libc::MAP_NORESERVE | libc::MAP_PRIVATE)
            .build()
    }

                                                      
       
                   
                                                                                               
                                                            
                                                          
    pub fn from_file(file_offset: FileOffset, size: usize) -> Result<Self> {
        MmapRegionBuilder::new_with_bitmap(size, B::with_len(size))
            .with_file_offset(file_offset)
            .with_mmap_prot(libc::PROT_READ | libc::PROT_WRITE)
            .with_mmap_flags(libc::MAP_NORESERVE | libc::MAP_SHARED)
            .build()
    }

                                                          
       
                   
                                                                                      
                                                                                            
                                                          
                                                                
                                                                                                
                                                                                                 
                                        
    pub fn build(
        file_offset: Option<FileOffset>,
        size: usize,
        prot: i32,
        flags: i32,
    ) -> Result<Self> {
        let mut builder = MmapRegionBuilder::new_with_bitmap(size, B::with_len(size))
            .with_mmap_prot(prot)
            .with_mmap_flags(flags);
        if let Some(v) = file_offset {
            builder = builder.with_file_offset(v);
        }
        builder.build()
    }

                                                                          
       
                                                                                                 
                                                                                               
                
       
                   
                                                                             
                                                          
                                                                                               
                                                                                               
                                         
       
                
       
                                                                                                   
                                                               
    pub unsafe fn build_raw(addr: *mut u8, size: usize, prot: i32, flags: i32) -> Result<Self> {
        MmapRegionBuilder::new_with_bitmap(size, B::with_len(size))
            .with_raw_mmap_pointer(addr)
            .with_mmap_prot(prot)
            .with_mmap_flags(flags)
            .build()
    }
}

impl<B: Bitmap> MmapRegion<B> {
                                                                                           
                                                                                           
                               
       
                                                                                       
    pub fn as_ptr(&self) -> *mut u8 {
        self.addr
    }

                                        
    pub fn size(&self) -> usize {
        self.size
    }

                                                                                            
    pub fn file_offset(&self) -> Option<&FileOffset> {
        self.file_offset.as_ref()
    }

                                                                                            
    pub fn prot(&self) -> i32 {
        self.prot
    }

                                                                                             
    pub fn flags(&self) -> i32 {
        self.flags
    }

                                                                             
    pub fn owned(&self) -> bool {
        self.owned
    }

                                                                        
                                                       
       
                                                                                              
                                
    pub fn fds_overlap<T: Bitmap>(&self, other: &MmapRegion<T>) -> bool {
        if let Some(f_off1) = self.file_offset() {
            if let Some(f_off2) = other.file_offset() {
                if f_off1.file().as_raw_fd() == f_off2.file().as_raw_fd() {
                    let s1 = f_off1.start();
                    let s2 = f_off2.start();
                    let l1 = self.len() as u64;
                    let l2 = other.len() as u64;

                    if s1 < s2 {
                        return s1 + l1 > s2;
                    } else {
                        return s2 + l2 > s1;
                    }
                }
            }
        }
        false
    }

                                       
    pub fn set_hugetlbfs(&mut self, hugetlbfs: bool) {
        self.hugetlbfs = Some(hugetlbfs)
    }

                                                 
    pub fn is_hugetlbfs(&self) -> Option<bool> {
        self.hugetlbfs
    }

                                                       
    pub fn bitmap(&self) -> &B {
        &self.bitmap
    }
}

impl<B: Bitmap> VolatileMemory for MmapRegion<B> {
    type B = B;

    fn len(&self) -> usize {
        self.size
    }

    fn get_slice(
        &self,
        offset: usize,
        count: usize,
    ) -> volatile_memory::Result<VolatileSlice<BS<B>>> {
        let _ = self.compute_end_offset(offset, count)?;

        Ok(
                                                                                                   
                                                
            unsafe {
                VolatileSlice::with_bitmap(
                    self.addr.add(offset),
                    count,
                    self.bitmap.slice_at(offset),
                    None,
                )
            },
        )
    }
}

impl<B> Drop for MmapRegion<B> {
    fn drop(&mut self) {
        if self.owned {
                                                                                          
                                                 
            unsafe {
                #[cfg(not(miri))]
                libc::munmap(self.addr as *mut libc::c_void, self.size);

                #[cfg(miri)]
                std::alloc::dealloc(
                    self.addr,
                    std::alloc::Layout::from_size_align(self.size, 8).unwrap(),
                );
            }
        }
    }
}

            
           
                                                 
                 

                       
                   
                       
                                         

                                    

                                            

                                                                                        
                                                                          
                
                                           
                        
                                                            
                                   
             
         
     

           
                               
                                             

                        

                                               
                                   
                                           
                                                                 
                   
                      
                                                                         
          
     

           
                                         
                                             

                        

                                               
                                   
                                           
                                                                 
                   
                      
                                                                         
          
                                           

                                                   
                               
                                   
                                           
                                                                 
                   
                      
                                                                         
          
                                                  

                                                   
                              
                                   
                                           
                                                                 
                   
                      
                                                                         
          
                                                 
     

           
                                               
                                     
                                                         
                              
                                     

                                            
                                                                                              

                                                  
                                                                    
                                                                 
                                                                      

                                                                                     
                                          
     

           
                                               
                                 
                                                               

                                                      
                                                            
                          
                        

                                       
                                  
                                                                 
                 
                 
                  
          
                                                                           

                                                                                         
                                  
                                                          
                 
                 
                  
          
                                                                      

                                                   
                                  
                                                          
                 
                 
                                    
          
                                                                

                                 
                                                                            

                                              
                                  
                                                              
                 
                 
                  
          
                                                                

                                              
               
                                                                                                 

                                   
                                                             
                                                                 
                                                                       
                           

                                    
                                                            
                                                                             
                                 
                                                                
                                              
                                                  
                                                                     

                                                                                
     

           
                                                                 
                                     
                     
                                                                         
                                                      
                                                            

                                                                                           
                                                                      

                                                                                              

                                   
                                                                 
                                                                       
                            
     

           
                                               
                                       
                                                               
                                                                            

                                                                                          
                                                                                             
                                      

                                                                                          
                                     

                                                                                  
                                     

                                                   
                                                            
                                 
                   
                                                                        
             
          
                                                                                    
                                      

                                                
                                                
                                      
     

           
                              
                                                                                           
                                            
                                                                          
                                                       
     
 
