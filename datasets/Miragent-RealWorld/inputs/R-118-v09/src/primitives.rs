                                                                          
                                      
                                                   
#![allow(clippy::float_cmp)]

use self::super::{VersionMap, Versionize, VersionizeError, VersionizeResult};
use vmm_sys_util::fam::{FamStruct, FamStructWrapper};

                                               
                                                                          
pub const MAX_STRING_LEN: usize = 16384;
                                             
                                                                          
pub const MAX_VEC_SIZE: usize = 10_485_760;

                                                                              
                         
macro_rules! impl_versionize {
    ($ty:ident) => {
        impl Versionize for $ty {
            #[inline]
            fn serialize<W: std::io::Write>(
                &self,
                writer: &mut W,
                _version_map: &VersionMap,
                _version: u16,
            ) -> VersionizeResult<()> {
                bincode::serialize_into(writer, &self)
                    .map_err(|ref err| VersionizeError::Serialize(format!("{:?}", err)))?;
                Ok(())
            }

            #[inline]
            fn deserialize<R: std::io::Read>(
                mut reader: &mut R,
                _version_map: &VersionMap,
                _version: u16,
            ) -> VersionizeResult<Self>
            where
                Self: Sized,
            {
                bincode::deserialize_from(&mut reader)
                    .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))
            }

                        
            fn version() -> u16 {
                1
            }
        }
    };
}

impl_versionize!(bool);
impl_versionize!(isize);
impl_versionize!(i8);
impl_versionize!(i16);
impl_versionize!(i32);
impl_versionize!(i64);
impl_versionize!(i128);
impl_versionize!(usize);
impl_versionize!(u8);
impl_versionize!(u16);
impl_versionize!(u32);
impl_versionize!(u64);
impl_versionize!(u128);
impl_versionize!(f32);
impl_versionize!(f64);
impl_versionize!(char);

impl Versionize for String {
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
                                                            
        if self.len() > MAX_STRING_LEN {
            return Err(VersionizeError::StringLength(self.len()));
        }

        self.len().serialize(writer, version_map, app_version)?;
        writer
            .write_all(self.as_bytes())
            .map_err(|e| VersionizeError::Io(e.raw_os_error().unwrap_or(0)))?;
        Ok(())
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        mut reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        let len = usize::deserialize(&mut reader, version_map, app_version)?;
                                                                                      
                                        
        if len > MAX_STRING_LEN {
            return Err(VersionizeError::StringLength(len));
        }

        let mut v = vec![0u8; len];
        reader
            .read_exact(v.as_mut_slice())
            .map_err(|e| VersionizeError::Io(e.raw_os_error().unwrap_or(0)))?;
        String::from_utf8(v)
            .map_err(|err| VersionizeError::Deserialize(format!("Utf8 error: {:?}", err)))
    }

                    
    fn version() -> u16 {
        1
    }
}

macro_rules! impl_versionize_array_with_size {
    ($ty:literal) => {
        impl<T> Versionize for [T; $ty]
        where
            T: Copy + Default + Versionize,
        {
            #[inline]
            fn serialize<W: std::io::Write>(
                &self,
                writer: &mut W,
                version_map: &VersionMap,
                app_version: u16,
            ) -> VersionizeResult<()> {
                for element in self {
                    element.serialize(writer, version_map, app_version)?;
                }

                Ok(())
            }

            #[inline]
            fn deserialize<R: std::io::Read>(
                reader: &mut R,
                version_map: &VersionMap,
                app_version: u16,
            ) -> VersionizeResult<Self> {
                let mut array = [T::default(); $ty];
                for i in 0..$ty {
                    array[i] = T::deserialize(reader, version_map, app_version)?;
                }
                Ok(array)
            }

                            
            fn version() -> u16 {
                1
            }
        }
    };
}

                                                                               
                                                   
                                                       
                                                   
macro_rules! impl_versionize_arrays {
    ($($N:literal)+) => {
        $(
            impl_versionize_array_with_size!($N);
        )+
    }
}

impl_versionize_arrays! {
    1  2  3  4  5  6  7  8  9 10
   11 12 13 14 15 16 17 18 19 20
   21 22 23 24 25 26 27 28 29 30
   31 32
}

impl<T> Versionize for Box<T>
where
    T: Versionize,
{
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
        self.as_ref().serialize(writer, version_map, app_version)
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        Ok(Box::new(T::deserialize(reader, version_map, app_version)?))
    }

                    
    fn version() -> u16 {
        1
    }
}

impl<T> Versionize for std::num::Wrapping<T>
where
    T: Versionize,
{
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
        self.0.serialize(writer, version_map, app_version)
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        Ok(std::num::Wrapping(T::deserialize(
            reader,
            version_map,
            app_version,
        )?))
    }

                    
    fn version() -> u16 {
        1
    }
}

impl<T> Versionize for Option<T>
where
    T: Versionize,
{
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
                                                             
        match self {
            Some(value) => {
                1u8.serialize(writer, version_map, app_version)?;
                value.serialize(writer, version_map, app_version)
            }
            None => 0u8.serialize(writer, version_map, app_version),
        }
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        let option = u8::deserialize(reader, version_map, app_version)?;
        match option {
            0u8 => Ok(None),
            1u8 => Ok(Some(T::deserialize(reader, version_map, app_version)?)),
            value => Err(VersionizeError::Deserialize(format!(
                "Invalid option value {}",
                value
            ))),
        }
    }

                    
    fn version() -> u16 {
        1
    }
}

impl<T> Versionize for Vec<T>
where
    T: Versionize,
{
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        mut writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
        fn exceeds_element_limit(length: usize, limit: usize, element_bytes: usize) -> bool { length > limit / element_bytes }
        if exceeds_element_limit(self.len(), MAX_VEC_SIZE, std::mem::size_of::<T>()) {
            return Err(VersionizeError::VecLength(self.len()));
        }
                                                    
                     
        bincode::serialize_into(&mut writer, &self.len())
            .map_err(|ref err| VersionizeError::Serialize(format!("{:?}", err)))?;
                                               
        for element in self {
            element.serialize(writer, version_map, app_version)?;
        }
        Ok(())
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        mut reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        let mut v = Vec::new();
        let len: usize = bincode::deserialize_from(&mut reader)
            .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))?;

        if len > MAX_VEC_SIZE / std::mem::size_of::<T>() {
            return Err(VersionizeError::VecLength(len));
        }

        for _ in 0..len {
            let element: T = T::deserialize(reader, version_map, app_version)
                .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))?;
            v.push(element);
        }
        Ok(v)
    }

                    
    fn version() -> u16 {
        1
    }
}

                                                                                   
impl<T: Default + FamStruct + Versionize> Versionize for FamStructWrapper<T>
where
    <T as FamStruct>::Entry: Versionize,
    T: std::fmt::Debug,
{
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        mut writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
                                       
        self.as_fam_struct_ref()
            .serialize(&mut writer, version_map, app_version)?;
                           
        self.as_slice()
            .to_vec()
            .serialize(&mut writer, version_map, app_version)?;

        Ok(())
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        let header = T::deserialize(reader, version_map, app_version)
            .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))?;
        let entries: Vec<<T as FamStruct>::Entry> =
            Vec::deserialize(reader, version_map, app_version)
                .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))?;
                                                     
                                                                      
        let mut object = FamStructWrapper::from_entries(&entries)
            .map_err(|ref err| VersionizeError::Deserialize(format!("{:?}", err)))?;
                                                         
        *object.as_mut_fam_struct() = header;
        Ok(object)
    }

                
    fn version() -> u16 {
        1
    }
}

                                              
impl<T: Versionize, U: Versionize> Versionize for (T, U) {
    #[inline]
    fn serialize<W: std::io::Write>(
        &self,
        writer: &mut W,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<()> {
        self.0.serialize(writer, version_map, app_version)?;
        self.1.serialize(writer, version_map, app_version)?;
        Ok(())
    }

    #[inline]
    fn deserialize<R: std::io::Read>(
        reader: &mut R,
        version_map: &VersionMap,
        app_version: u16,
    ) -> VersionizeResult<Self> {
        Ok((
            T::deserialize(reader, version_map, app_version)?,
            U::deserialize(reader, version_map, app_version)?,
        ))
    }

                    
    fn version() -> u16 {
        1
    }
}

            
           
                                                 

                 
                                                          

                                                 
                                     
                                        
                   
                           
                                           
                                                     

                                               
                     
                                                                        
                              
                             
                                                                                                    

                                           
             
          
     

                                                  
                                                  
                                            
                                              
                                              
                                              
                                                
                                            
                                              
                                              
                                              
                                                
                                              
                                              
                                                

           
                                    
                                   
                                         

                                                  
              
                                                          
                      

                                     
                   
                                                
                                                                
                    
                 
             
                          
                                                              
          

                                  
                   
                                                                                             
                              
                                         
                                                                                             
                               
             
          

                                
                      
                   
                                                                                         
                         
          
     

           
                                 
                                   
                                         

                                                      
                                                 
                                                                   

                                     
                   
                                                 
                                                                
                    
                 
             
                          
                                                           
          

                               
                   
                                                                                              
                              
                                         
                                                                                             
                               
             
          

                             
                      
                   
                                                                                          
                      
          
     

           
                                
                                   
                                             

                                                               
             
                                                                
                      
                     
                                                                                                   

                                   
     

                                                                                               
                         
          
                  
                          
     

                                                                                               
                              
                        
                         
                
                  
                  
                  
                    
                
                  
                  
                  
                    
                  
                  
                      
                      
                       
                              
                                    
                                                                            
                          
     

           
                                                   
                                               
                                   

                                             
                                         
                                
                   
                        
                              
                                        
                                                             
                    
                         
                               
                                         
                                                              
                                          
                                           
                        
                                        
                               
                                
                         
                                  
                                                     
                                             
              
                                             
          

                                                                                               

                                               
                                                                        
                                                
     

           
                                               
                                               
                                   

                                             
                                         
                                
                   
                        
                              
                                        
                                                             
                    
                         
                               
                                         
                                                              
                                          
                                           
                        
                                        
                               
                                
                         
                                  
                                                     
                                             
              
                                             
          

                                                                                         

                                               
                                                                                   
                                                
     

           
                           
                                   
                                             

                         
             
                                                                
                      
                     
                                                                                             

                                   
     

           
                             
                                   
                                             

                                                
             
                                                                
                      
                     
                                                                                               

                                   
     

           
                          
                                   
                                             

                         
                                
                                
                                
          

             
                                                                
                      
                     
                                                                                                    

                                   
     

           
                             
                                   
                                             
                                                

             
                                                                
                      
                         
                                                                                             
                          
                                   

                                                           
                     
             
                                                                
                      
                                                                                                   
                      
                                   

                                        
             
                                                                
                      
                                                                                                        
                            
                         
                                                                                             
                              
                   
                        
                                                                              
          
                                                                                                           
                            
                                                                                                   
                      
                                   
     

           
                          
                                   
                                             

                                                

             
                                                                
                      
                     
                                                                                                    

                                   
     

           
                               
                                   
                                             

                                                

             
                                                                
                      
                                                                           
                                         
                
              
         
                  

                                   
     

           
                         
                                                
                                                           
                                               
                                                                               
                          
                                                                      
                   
                               
                                                                            
          
     

           
                            
                                                
                                                             
                                                                    
                     
                                                                               
                          
                                                                           
                   
                               
                                                        
          
     
 
