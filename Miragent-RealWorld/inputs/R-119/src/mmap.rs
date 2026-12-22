                                                                   
  
                                                                                   
  
                                                                        
                                                                         
                                          
  
                                                      

                                                                                     
   
                                                                                     

use std::borrow::Borrow;
use std::io::{Read, Write};
#[cfg(unix)]
use std::io::{Seek, SeekFrom};
use std::ops::Deref;
use std::result;
use std::sync::atomic::Ordering;
use std::sync::Arc;

use crate::address::Address;
use crate::bitmap::{Bitmap, BS};
use crate::guest_memory::{
    self, FileOffset, GuestAddress, GuestMemory, GuestMemoryIterator, GuestMemoryRegion,
    GuestUsize, MemoryRegionAddress,
};
use crate::volatile_memory::{VolatileMemory, VolatileSlice};
use crate::{AtomicAccess, Bytes};

#[cfg(all(not(feature = "xen"), unix))]
pub use crate::mmap_unix::{Error as MmapRegionError, MmapRegion, MmapRegionBuilder};

#[cfg(all(feature = "xen", unix))]
pub use crate::mmap_xen::{Error as MmapRegionError, MmapRange, MmapRegion, MmapXenFlags};

#[cfg(windows)]
pub use crate::mmap_windows::MmapRegion;
#[cfg(windows)]
pub use std::io::Error as MmapRegionError;

                                                                 
pub trait NewBitmap: Bitmap + Default {
                                                                   
    fn with_len(len: usize) -> Self;
}

impl NewBitmap for () {
    fn with_len(_len: usize) -> Self {}
}

                                                     
#[derive(Debug, thiserror::Error)]
pub enum Error {
                                                                                      
                       
    #[error("Adding the guest base address to the length of the underlying mapping resulted in an overflow")]
    InvalidGuestRegion,
                                             
    #[error("{0}")]
    MmapRegion(MmapRegionError),
                               
    #[error("No memory region found")]
    NoMemoryRegion,
                                                             
    #[error("Some of the memory regions intersect with each other")]
    MemoryRegionOverlap,
                                                        
    #[error("The provided memory regions haven't been sorted")]
    UnsortedMemoryRegions,
}

                                                                             
#[cfg(unix)]
                                                                           
   
                                                                                           
                                                                                           
pub fn check_file_offset(
    file_offset: &FileOffset,
    size: usize,
) -> result::Result<(), MmapRegionError> {
    let mut file = file_offset.file();
    let start = file_offset.start();

    if let Some(end) = start.checked_add(size as u64) {
        let filesize = file
            .seek(SeekFrom::End(0))
            .map_err(MmapRegionError::SeekEnd)?;
        file.rewind().map_err(MmapRegionError::SeekStart)?;
        if filesize < end {
            return Err(MmapRegionError::MappingPastEof);
        }
    } else {
        return Err(MmapRegionError::InvalidOffsetLength);
    }

    Ok(())
}

                                                                                             
                                         
   
                                                                                             
                                                        
#[derive(Debug)]
pub struct GuestRegionMmap<B = ()> {
    mapping: MmapRegion<B>,
    guest_base: GuestAddress,
}

impl<B> Deref for GuestRegionMmap<B> {
    type Target = MmapRegion<B>;

    fn deref(&self) -> &MmapRegion<B> {
        &self.mapping
    }
}

impl<B: Bitmap> GuestRegionMmap<B> {
                                                                                 
    pub fn new(mapping: MmapRegion<B>, guest_base: GuestAddress) -> result::Result<Self, Error> {
        if guest_base.0.checked_add(mapping.size() as u64).is_none() {
            return Err(Error::InvalidGuestRegion);
        }

        Ok(GuestRegionMmap {
            mapping,
            guest_base,
        })
    }
}

#[cfg(not(feature = "xen"))]
impl<B: NewBitmap> GuestRegionMmap<B> {
                                                                                             
    pub fn from_range(
        addr: GuestAddress,
        size: usize,
        file: Option<FileOffset>,
    ) -> result::Result<Self, Error> {
        let region = if let Some(ref f_off) = file {
            MmapRegion::from_file(f_off.clone(), size)
        } else {
            MmapRegion::new(size)
        }
        .map_err(Error::MmapRegion)?;

        Self::new(region, addr)
    }
}

#[cfg(feature = "xen")]
impl<B: NewBitmap> GuestRegionMmap<B> {
                                                                                                  
                                                                                                  
    pub fn from_range(
        addr: GuestAddress,
        size: usize,
        file: Option<FileOffset>,
    ) -> result::Result<Self, Error> {
        let range = MmapRange::new_unix(size, file, addr);

        let region = MmapRegion::from_range(range).map_err(Error::MmapRegion)?;
        Self::new(region, addr)
    }
}

impl<B: Bitmap> Bytes<MemoryRegionAddress> for GuestRegionMmap<B> {
    type E = guest_memory::Error;

                  
                                                
       
           
                                                                
         
                                                
                                                                                     
                                                      
         
                    
                                                          
                                                       
                           
           
    fn write(&self, buf: &[u8], addr: MemoryRegionAddress) -> guest_memory::Result<usize> {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .write(buf, maddr)
            .map_err(Into::into)
    }

                  
                                                           
       
           
                                                                
         
                                                
                                                                                     
                                                      
         
                                 
                    
                                            
                                                        
                            
           
    fn read(&self, buf: &mut [u8], addr: MemoryRegionAddress) -> guest_memory::Result<usize> {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .read(buf, maddr)
            .map_err(Into::into)
    }

    fn write_slice(&self, buf: &[u8], addr: MemoryRegionAddress) -> guest_memory::Result<()> {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .write_slice(buf, maddr)
            .map_err(Into::into)
    }

    fn read_slice(&self, buf: &mut [u8], addr: MemoryRegionAddress) -> guest_memory::Result<()> {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .read_slice(buf, maddr)
            .map_err(Into::into)
    }

                  
       
                                      
       
           
                                                                         
                            
                              
         
                                                
                                                                                 
                                                      
                                          
                                        
                                                                                                   
                
                  
                                                                        
                                                                             
            
       
                                          
                                                                          
       
                                                                                     
                              
                                
                                                                
           
    fn read_from<F>(
        &self,
        addr: MemoryRegionAddress,
        src: &mut F,
        count: usize,
    ) -> guest_memory::Result<usize>
    where
        F: Read,
    {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .read_from::<F>(maddr, src, count)
            .map_err(Into::into)
    }

                  
       
                                      
       
           
                                                                         
                            
                              
         
                                                
                                                                                 
                                                      
                                          
                                        
                                                                                                   
                
                  
                                                                        
                                                                             
            
       
                                                
                                                                          
       
                                                                                     
                              
                                
                                                                
           
    fn read_exact_from<F>(
        &self,
        addr: MemoryRegionAddress,
        src: &mut F,
        count: usize,
    ) -> guest_memory::Result<()>
    where
        F: Read,
    {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .read_exact_from::<F>(maddr, src, count)
            .map_err(Into::into)
    }

                                                         
       
                  
       
                                             
       
           
                           
                                    
                                                                         
         
                                                
                                                                                 
                                                      
                                        
                                   
                                         
                        
                              
                                                
                
                  
                                                 
                                                
            
       
                                               
                                                                 
           
    fn write_to<F>(
        &self,
        addr: MemoryRegionAddress,
        dst: &mut F,
        count: usize,
    ) -> guest_memory::Result<usize>
    where
        F: Write,
    {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .write_to::<F>(maddr, dst, count)
            .map_err(Into::into)
    }

                                                         
       
                  
       
                                             
       
           
                           
                                    
                                                                         
         
                                                
                                                                                 
                                                      
                                        
                                   
                                         
                        
                              
                                                
                
                  
                                                 
                                                
            
       
                                                   
                                                                 
           
    fn write_all_to<F>(
        &self,
        addr: MemoryRegionAddress,
        dst: &mut F,
        count: usize,
    ) -> guest_memory::Result<()>
    where
        F: Write,
    {
        let maddr = addr.raw_value() as usize;
        self.as_volatile_slice()
            .unwrap()
            .write_all_to::<F>(maddr, dst, count)
            .map_err(Into::into)
    }

    fn store<T: AtomicAccess>(
        &self,
        val: T,
        addr: MemoryRegionAddress,
        order: Ordering,
    ) -> guest_memory::Result<()> {
        self.as_volatile_slice().and_then(|s| {
            s.store(val, addr.raw_value() as usize, order)
                .map_err(Into::into)
        })
    }

    fn load<T: AtomicAccess>(
        &self,
        addr: MemoryRegionAddress,
        order: Ordering,
    ) -> guest_memory::Result<T> {
        self.as_volatile_slice()
            .and_then(|s| s.load(addr.raw_value() as usize, order).map_err(Into::into))
    }
}

impl<B: Bitmap> GuestMemoryRegion for GuestRegionMmap<B> {
    type B = B;

    fn len(&self) -> GuestUsize {
        self.mapping.size() as GuestUsize
    }

    fn start_addr(&self) -> GuestAddress {
        self.guest_base
    }

    fn bitmap(&self) -> &Self::B {
        self.mapping.bitmap()
    }

    fn get_host_address(&self, addr: MemoryRegionAddress) -> guest_memory::Result<*mut u8> {
                                                                   
                                                                             
        self.check_address(addr)
            .ok_or(guest_memory::Error::InvalidBackendAddress)
            .map(|addr| {
                self.mapping
                    .as_ptr()
                    .wrapping_offset(addr.raw_value() as isize)
            })
    }

    fn file_offset(&self) -> Option<&FileOffset> {
        self.mapping.file_offset()
    }

    fn get_slice(
        &self,
        offset: MemoryRegionAddress,
        count: usize,
    ) -> guest_memory::Result<VolatileSlice<BS<B>>> {
        let slice = self.mapping.get_slice(offset.raw_value() as usize, count)?;
        Ok(slice)
    }

    #[cfg(target_os = "linux")]
    fn is_hugetlbfs(&self) -> Option<bool> {
        self.mapping.is_hugetlbfs()
    }
}

                                                                                        
                           
   
                                                                                          
                                                                                     
                                                 
#[derive(Clone, Debug, Default)]
pub struct GuestMemoryMmap<B = ()> {
    regions: Vec<Arc<GuestRegionMmap<B>>>,
}

impl<B: NewBitmap> GuestMemoryMmap<B> {
                                                    
    pub fn new() -> Self {
        Self::default()
    }

                                                                                    
       
                                                                                                  
    pub fn from_ranges(ranges: &[(GuestAddress, usize)]) -> result::Result<Self, Error> {
        Self::from_ranges_with_files(ranges.iter().map(|r| (r.0, r.1, None)))
    }

                                                                                    
       
                                                                                               
                                 
    pub fn from_ranges_with_files<A, T>(ranges: T) -> result::Result<Self, Error>
    where
        A: Borrow<(GuestAddress, usize, Option<FileOffset>)>,
        T: IntoIterator<Item = A>,
    {
        Self::from_regions(
            ranges
                .into_iter()
                .map(|x| {
                    GuestRegionMmap::from_range(x.borrow().0, x.borrow().1, x.borrow().2.clone())
                })
                .collect::<result::Result<Vec<_>, Error>>()?,
        )
    }
}

impl<B: Bitmap> GuestMemoryMmap<B> {
                                                                 
       
                   
       
                                            
                                                                             
                                              
    pub fn from_regions(mut regions: Vec<GuestRegionMmap<B>>) -> result::Result<Self, Error> {
        Self::from_arc_regions(regions.drain(..).map(Arc::new).collect())
    }

                                                                     
       
                                                                   
                                                                                
                                                                                
                                                                   
       
                   
       
                                                  
                                                                             
                                              
    pub fn from_arc_regions(regions: Vec<Arc<GuestRegionMmap<B>>>) -> result::Result<Self, Error> {
        if regions.is_empty() {
            return Err(Error::NoMemoryRegion);
        }

        for window in regions.windows(2) {
            let prev = &window[0];
            let next = &window[1];

            if prev.start_addr() > next.start_addr() {
                return Err(Error::UnsortedMemoryRegions);
            }

            if prev.last_addr() >= next.start_addr() {
                return Err(Error::MemoryRegionOverlap);
            }
        }

        Ok(Self { regions })
    }

                                                                                             
       
                   
                                                                             
    pub fn insert_region(
        &self,
        region: Arc<GuestRegionMmap<B>>,
    ) -> result::Result<GuestMemoryMmap<B>, Error> {
        let mut regions = self.regions.clone();
        regions.push(region);
        regions.sort_by_key(|x| x.start_addr());

        Self::from_arc_regions(regions)
    }

                                                                                            
                                                     
       
                   
                                                          
                                                  
    pub fn remove_region(
        &self,
        base: GuestAddress,
        size: GuestUsize,
    ) -> result::Result<(GuestMemoryMmap<B>, Arc<GuestRegionMmap<B>>), Error> {
        if let Ok(region_index) = self.regions.binary_search_by_key(&base, |x| x.start_addr()) {
            if self.regions.get(region_index).unwrap().mapping.size() as GuestUsize == size {
                let mut regions = self.regions.clone();
                let region = regions.remove(region_index);
                return Ok((Self { regions }, region));
            }
        }

        Err(Error::InvalidGuestRegion)
    }
}

                                                       
   
                                                                                    
pub struct Iter<'a, B>(std::slice::Iter<'a, Arc<GuestRegionMmap<B>>>);

impl<'a, B> Iterator for Iter<'a, B> {
    type Item = &'a GuestRegionMmap<B>;
    fn next(&mut self) -> Option<Self::Item> {
        self.0.next().map(AsRef::as_ref)
    }
}

impl<'a, B: 'a> GuestMemoryIterator<'a, GuestRegionMmap<B>> for GuestMemoryMmap<B> {
    type Iter = Iter<'a, B>;
}

impl<B: Bitmap + 'static> GuestMemory for GuestMemoryMmap<B> {
    type R = GuestRegionMmap<B>;

    type I = Self;

    fn num_regions(&self) -> usize {
        self.regions.len()
    }

    fn find_region(&self, addr: GuestAddress) -> Option<&GuestRegionMmap<B>> {
        let index = match self.regions.binary_search_by_key(&addr, |x| x.start_addr()) {
            Ok(x) => Some(x),
                                                                     
            Err(x) if (x > 0 && addr <= self.regions[x - 1].last_addr()) => Some(x - 1),
            _ => None,
        };
        index.map(|x| self.regions[x].as_ref())
    }

    fn iter(&self) -> Iter<B> {
        Iter(self.regions.iter())
    }
}

            
           
                                                 
                              

                 

                                                           
                                    
                                 

                      
                 
                        
                                         

                                                      
                                                      
                                            

           
                    
                                               
                                   
     

                               
                                                        
                                                           
       
                                         

                                                 
                                                                            
                                                                 
                                                                      
                                                                               
                                           
                                                       
             
                                                         
         
                                                                          
                   
                                          
         
                                                      
                                                          

                                                                   
         
     

                             
                                                  
                                         
                                                     
     

                                          
                                                  
                                         
                                      
                           
                       
                                                   
                                                                                          
                  
                           
         
     

                                              
                                                  
                                         
                                          
                           
                       
                                                   
                                                                                                    
                  
                           
         
     

                                        
                                                  
                                         
                                                                                     
                   
                                               
                                                             
                                                        

                                                                         
              
                       

                                                         
     

           
                                
                                 

                   
                    
                       
                                                                      
              
                                                  
          

                   
                    
                       
                                                                  
                          
                             
              
                                                  
          

                   
                    
                       
                                                                    
                          
                             
              
                                                  
          

                   
                    
                       
                                                                        
                          
                             
              
                                                  
          
     

           
                                          
                                                                                            

                   
                    
                       
                                                                      
              
                                                       
          

                   
                    
                       
                                                                  
                          
                             
              
                                                       
          

                   
                    
                       
                                                                    
                          
                             
              
                                                       
          

                   
                    
                       
                                                                        
                          
                             
              
                                                       
          
     

           
                                       
                                                                                             

                   
                    
                       
                                                                      
              
                                                         
          

                   
                    
                       
                                                                  
                          
                             
              
                                                         
          

                   
                    
                       
                                                                    
                          
                             
              
                                                         
          

                   
                    
                       
                                                                        
                          
                             
              
                                                         
          
     

           
                                    
                                                                                             

                                               
                                               

                                                                                           

                                
                                                               
                             
          

                                
                                                                 
                             
          

                                
                                                                     
                             
          
     

           
                     
                                                                               
                                                                
                                  
                                                                    
     

           
                                               
                           
                                                         
                                          
                                                 

                                               
                                                                                                    
                                 
                   
                                                                       
                            
          
                                                             
     

           
                                
                                                      
                                   
                                                      
                                   

                                            
                                              
                       
                                                                                                 
                                                                                 
                                                               
                                                               
          
                  

                                                                       
                                                
                                                                     
                                                                      
                                                                     
                                                                      
         
     

           
                             
                                                      
                                   
                                                      
                                   

                                            
                                              
                       
                                                                                                 
                                                                                 
                                                               
                                                               
          
                  

                                                                       
                                                
                       
                                                             
                                         
              
                                                                           
                       
                                                             
                                         
              
                                                                           
         
     

           
                              
                                                      
                                   
                                                      
                                   

                                            
                                              
                       
                                                                                                 
                                                                                 
                                                               
                                                               
          
                  

                                                                       
                                                
                                                                             
                                                                                     
                                                                                     
                                                
                                                      
                                                          
         
     

           
                                
                                                      
                                   
                                                      
                                   

                                            
                                              
                       
                                                                                                 
                                                                                 
                                                               
                                                               
          
                  

                                                                       
                                                
                                                                              
                                                                                
                                                                                
                       
                     
                                                                            
              
                                                            
         
     

           
                     
                                                     
                                  

                                           
                                                                                      
                                                                                  
                       
                  
                                        
           
                  

                                                                       
                                                
                                              

                                                                            
                                 
                                             
                         
                                    
                          

                                           
                                                       
                                        
         
     

           
                        
                                                      
                                    
                                                      
                                    

                                            
                                               
                                            
                                             
                                            

                
                                                                                                   
                                                                          
                                                                
                                                                
          
                  

                                                  
                                  
                                                  
                                                  
                       
                                                                             
                                                               
              
                       
                                                                              
                        
                                                                          
                                          
                                                                    
                 
              

                                                             
                                                                   
                                                                      
                                                                            
                                   
                                   
         
     

           
                         
                                                     
                                  

                                                  
                                                                               
                                                                           
                       
                  
                                        
           
                  

                                                  
                                  
                                              

                                                                     

                                    
                                                             
                                        

                                              
                                                                     
                                                             
                                              
                                              
         
     

           
                                     
                                                     
                                  

                                                                                         
                                                                           
                                 
                  
                                        
           
                  

                                                  
                                  
                                            
                                          
                                                           
                    
                                                                                     
              
                                               
                                                                      
                          
                                                        
                           
                                     
                    
                                               
             

                                      
                                                                   
                          
                           
                                                                 
                    
                                                               
              
         
     

           
                                  
                                
                           
                                             
                                                
          
                                              
                                                                 

                                 
                                                                
         

                                 
                                                                                
         
                                              

                       
                   
                                
                                                   

                                                           
                                                           
     

           
                      
                                
                           
                                             
                                                
          
                                              
                                                                           
                              

                                  
                                                                
         

                                  
                                                                                
         
                                              

                       
                   
                                
                                                   

                                                           
                                                           
     

           
                                     
                                                      
                                    
                                                      
                                    

                                            
                                               
                
                                                                                                   
                                                                          
                                                                
                                                                
          
                  

                                                  
                                  
                                              
                                                                              
                                    
                                                                      
                                        
         
     

           
                                                 
                                                     
                                  

                                           
                                                                               
                                                      
                                                         
                                                

                                                            
                       
                  
                                        
           
                  
                                                      
                                                         
                                                
     

                                                                           
                                                                          
                                                               
                                                                                                
           
                
                                                             
                                                     
                                   
                                                               
                            

                                           
                                                                               
                                                      
                                                         
                                                

                                                            
                       
                  
                                             
           
                  
                                                      
                                                         
                                                
                                                                  
     

           
                                  
                                 
                           
                                             
                                                   
          
                                                                           
                                   
                                              

                  
                                                                                               
                                                 
                  
                                                                                               
                                                 
                  
                                                                                               
                                                 
                  
                                                                                               
                                            

                                              
                                        

                                                                     
                                                                     
                                                                     
                                                                     
                                                                        
     

           
                                  
                                 
                           
                                             
                                                   
          
                                                                           
                                   
                                              

                                                            
                                                                 
                                                                                      

                                              
                                        

                                                                     
                                                                 
     

           
                                           
                                                                                        

                       
                                                    
                               
                                                                      
                                            

                       
                                                    
                             
                                                                      
                                  

                                                             
                                                    
                               
                                                                   
     

           
                                                   
                                
                                                                                              

                             
                                                        
                                             

                           
                               
                                                     
                   
                                
     

           
                                      
                                          
                                              
                       
                                                                                                 

                        
                               
                             
                                                       
                      
                                            

                               
                             
                                                       
                      
                                            

                       
                         
                                              
                     
                         

                                                   
                                                                      
                                                                          
                                                                          
     

           
                              
                                          
                                              
                                              
                                                       
                                 
                                 
                                 
          
                  

                   
                                                         
                                     
          
                   
                                                         
                                     
          
                   
                                                         
                                     
          
                                                                       
                                                                                 

                                                                       
                   
                                                             
                                         
          
     

           
                           
                                          
                                              
                                              
                                                       
                                 
                                 
                                 
          
                  

                                                         
                                                           
                                                           
                                                            
                                                           
                                                           
                                                            
                                                            
                                                                      
     

           
                               
                                                                                         

                                                   
                   
                                   
                                        
          
     

           
                              
                                         
                                                                                               
                         
           
     
 
