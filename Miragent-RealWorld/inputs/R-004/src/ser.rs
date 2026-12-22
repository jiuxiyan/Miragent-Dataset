//! Serializing Rust data types into CDR.

use std::{self, io::Write, marker::PhantomData};

use byteorder::{ByteOrder, WriteBytesExt};
use serde::ser;

use crate::error::{Error, Result};
use crate::size::{
    calc_serialized_data_size, calc_serialized_data_size_bounded, Infinite, SizeLimit,
};

/// A serializer that writes values into a buffer.
pub struct Serializer<W, E> {
    writer: W,
    pos: u64,
    phantom: PhantomData<E>,
}

impl<W, E> Serializer<W, E>
where
    W: Write,
    E: ByteOrder,
{
    pub fn new(writer: W) -> Self {
        Self {
            writer,
            pos: 0,
            phantom: PhantomData,
        }
    }

    fn add_pos(&mut self, size: u64) {
        self.pos += size;
    }

    pub(crate) fn reset_pos(&mut self) {
        self.pos = 0;
    }

    fn set_pos_of<T>(&mut self) -> Result<()> {
        self.write_padding_of::<T>()?;
        self.add_pos(std::mem::size_of::<T>() as u64);
        Ok(())
    }

    fn write_padding_of<T>(&mut self) -> Result<()> {
        // Calculate the required padding to align with 1-byte, 2-byte, 4-byte, 8-byte boundaries
        // Instead of using the slow modulo operation '%', the faster bit-masking is used
        const PADDING: [u8; 8] = [0; 8];
        let alignment = std::mem::size_of::<T>();
        let rem_mask = alignment - 1; // mask like 0x0, 0x1, 0x3, 0x7
        match (self.pos as usize) & rem_mask {
            0 => Ok(()),
            n @ 1..=7 => {
                let amt = alignment - n;
                self.pos += amt as u64;
                self.writer.write_all(&PADDING[..amt]).map_err(Into::into)
            }
            _ => unreachable!(),
        }
    }

    fn write_usize_as_u32(&mut self, v: usize) -> Result<()> {
        if v > std::u32::MAX as usize {
            return Err(Error::NumberOutOfRange);
        }

        ser::Serializer::serialize_u32(self, v as u32)
    }
}

impl<'a, W, E> ser::Serializer for &'a mut Serializer<W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;
    type SerializeSeq = Compound<'a, W, E>;
    type SerializeTuple = Compound<'a, W, E>;
    type SerializeTupleStruct = Compound<'a, W, E>;
    type SerializeTupleVariant = Compound<'a, W, E>;
    type SerializeMap = Compound<'a, W, E>;
    type SerializeStruct = Compound<'a, W, E>;
    type SerializeStructVariant = Compound<'a, W, E>;

    fn serialize_bool(self, v: bool) -> Result<Self::Ok> {
        self.set_pos_of::<bool>()?;
        self.writer
            .write_u8(if v { 1 } else { 0 })
            .map_err(Into::into)
    }

    fn serialize_u8(self, v: u8) -> Result<Self::Ok> {
        self.set_pos_of::<u8>()?;
        self.writer.write_u8(v).map_err(Into::into)
    }

    fn serialize_u16(self, v: u16) -> Result<Self::Ok> {
        self.set_pos_of::<u16>()?;
        self.writer.write_u16::<E>(v).map_err(Into::into)
    }

    fn serialize_u32(self, v: u32) -> Result<Self::Ok> {
        self.set_pos_of::<u32>()?;
        self.writer.write_u32::<E>(v).map_err(Into::into)
    }

    fn serialize_u64(self, v: u64) -> Result<Self::Ok> {
        self.set_pos_of::<u64>()?;
        self.writer.write_u64::<E>(v).map_err(Into::into)
    }

    fn serialize_i8(self, v: i8) -> Result<Self::Ok> {
        self.set_pos_of::<i8>()?;
        self.writer.write_i8(v).map_err(Into::into)
    }

    fn serialize_i16(self, v: i16) -> Result<Self::Ok> {
        self.set_pos_of::<i16>()?;
        self.writer.write_i16::<E>(v).map_err(Into::into)
    }

    fn serialize_i32(self, v: i32) -> Result<Self::Ok> {
        self.set_pos_of::<i32>()?;
        self.writer.write_i32::<E>(v).map_err(Into::into)
    }

    fn serialize_i64(self, v: i64) -> Result<Self::Ok> {
        self.set_pos_of::<i64>()?;
        self.writer.write_i64::<E>(v).map_err(Into::into)
    }

    fn serialize_f32(self, v: f32) -> Result<Self::Ok> {
        self.set_pos_of::<f32>()?;
        self.writer.write_f32::<E>(v).map_err(Into::into)
    }

    fn serialize_f64(self, v: f64) -> Result<Self::Ok> {
        self.set_pos_of::<f64>()?;
        self.writer.write_f64::<E>(v).map_err(Into::into)
    }

    fn serialize_char(self, v: char) -> Result<Self::Ok> {
        let width = v.len_utf8();
        if width != 1 {
            Err(Error::InvalidChar(v))
        } else {
            let mut buf = [0u8; 1];
            v.encode_utf8(&mut buf);
            self.add_pos(width as u64);
            self.writer.write_all(&buf[..width]).map_err(Into::into)
        }
    }

    fn serialize_str(self, v: &str) -> Result<Self::Ok> {
        let terminating_char = [0u8];
        let l = v.len() + terminating_char.len();
        self.write_usize_as_u32(l)?;
        self.add_pos(l as u64);
        self.writer.write_all(v.as_bytes())?;
        self.writer.write_all(&terminating_char).map_err(Into::into)
    }

    fn serialize_bytes(self, v: &[u8]) -> Result<Self::Ok> {
        let l = v.len();
        self.write_usize_as_u32(l)?;
        self.add_pos(l as u64);
        self.writer.write_all(v).map_err(Into::into)
    }

    fn serialize_none(self) -> Result<Self::Ok> {
        Err(Error::TypeNotSupported)
    }

    fn serialize_some<T: ?Sized>(self, _v: &T) -> Result<Self::Ok>
    where
        T: ser::Serialize,
    {
        Err(Error::TypeNotSupported)
    }

    fn serialize_unit(self) -> Result<Self::Ok> {
        Ok(())
    }

    fn serialize_unit_struct(self, _name: &'static str) -> Result<Self::Ok> {
        Ok(())
    }

    fn serialize_unit_variant(
        self,
        _name: &'static str,
        variant_index: u32,
        _variant: &'static str,
    ) -> Result<Self::Ok> {
        self.serialize_u32(variant_index)
    }

    fn serialize_newtype_struct<T: ?Sized>(self, _name: &'static str, value: &T) -> Result<Self::Ok>
    where
        T: ser::Serialize,
    {
        value.serialize(self)
    }

    fn serialize_newtype_variant<T: ?Sized>(
        self,
        _name: &'static str,
        variant_index: u32,
        _variant: &'static str,
        value: &T,
    ) -> Result<Self::Ok>
    where
        T: ser::Serialize,
    {
        self.serialize_u32(variant_index)?;
        value.serialize(self)
    }

    fn serialize_seq(self, len: Option<usize>) -> Result<Self::SerializeSeq> {
        let len = len.ok_or(Error::SequenceMustHaveLength)?;
        self.write_usize_as_u32(len)?;
        Ok(Compound { ser: self })
    }

    fn serialize_tuple(self, _len: usize) -> Result<Self::SerializeTuple> {
        Ok(Compound { ser: self })
    }

    fn serialize_tuple_struct(
        self,
        _name: &'static str,
        _len: usize,
    ) -> Result<Self::SerializeTupleStruct> {
        Ok(Compound { ser: self })
    }

    fn serialize_tuple_variant(
        self,
        _name: &'static str,
        variant_index: u32,
        _variant: &'static str,
        _len: usize,
    ) -> Result<Self::SerializeTupleVariant> {
        self.serialize_u32(variant_index)?;
        Ok(Compound { ser: self })
    }

    fn serialize_map(self, _len: Option<usize>) -> Result<Self::SerializeMap> {
        Err(Error::TypeNotSupported)
    }

    fn serialize_struct(self, _name: &'static str, _len: usize) -> Result<Self::SerializeStruct> {
        Ok(Compound { ser: self })
    }

    fn serialize_struct_variant(
        self,
        _name: &'static str,
        variant_index: u32,
        _variant: &'static str,
        _len: usize,
    ) -> Result<Self::SerializeStructVariant> {
        self.serialize_u32(variant_index)?;
        Ok(Compound { ser: self })
    }

    fn is_human_readable(&self) -> bool {
        false
    }
}

#[doc(hidden)]
pub struct Compound<'a, W: 'a, E: 'a> {
    ser: &'a mut Serializer<W, E>,
}

impl<'a, W, E> ser::SerializeSeq for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_element<T: ?Sized>(&mut self, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeTuple for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_element<T: ?Sized>(&mut self, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeTupleStruct for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_field<T: ?Sized>(&mut self, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeTupleVariant for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_field<T: ?Sized>(&mut self, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeMap for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_key<T: ?Sized>(&mut self, key: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        key.serialize(&mut *self.ser)
    }

    #[inline]
    fn serialize_value<T: ?Sized>(&mut self, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeStruct for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_field<T: ?Sized>(&mut self, _key: &'static str, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

impl<'a, W, E> ser::SerializeStructVariant for Compound<'a, W, E>
where
    W: Write,
    E: ByteOrder,
{
    type Ok = ();
    type Error = Error;

    #[inline]
    fn serialize_field<T: ?Sized>(&mut self, _key: &'static str, value: &T) -> Result<()>
    where
        T: ser::Serialize,
    {
        value.serialize(&mut *self.ser)
    }

    #[inline]
    fn end(self) -> Result<()> {
        Ok(())
    }
}

/// Serializes a serializable object into a `Vec` of bytes.
pub fn serialize_data<T: ?Sized, S, E>(value: &T, size_limit: S) -> Result<Vec<u8>>
where
    T: ser::Serialize,
    S: SizeLimit,
    E: ByteOrder,
{
    let mut writer = match size_limit.limit() {
        Some(limit) => {
            let actual_size = calc_serialized_data_size_bounded(value, limit)?;
            Vec::with_capacity(actual_size as usize)
        }
        None => {
            let size = calc_serialized_data_size(value) as usize;
            Vec::with_capacity(size)
        }
    };

    serialize_data_into::<_, _, _, E>(&mut writer, value, Infinite)?;
    Ok(writer)
}

/// Serializes an object directly into a `Write`.
pub fn serialize_data_into<W, T: ?Sized, S, E>(writer: W, value: &T, size_limit: S) -> Result<()>
where
    W: Write,
    T: ser::Serialize,
    S: SizeLimit,
    E: ByteOrder,
{
    if let Some(limit) = size_limit.limit() {
        calc_serialized_data_size_bounded(value, limit)?;
    }

    let mut serializer = Serializer::<_, E>::new(writer);
    ser::Serialize::serialize(value, &mut serializer)
}

            
           
                 
                                             

           
                          
                     
                   
                                                                     
                      
          
                   
                                                                        
                      
          
     

           
                         
                    
                   
                                                                     
                      
          
                   
                                                                        
                      
          
     

           
                           
                         
                   
                                                                     
                            
          
                   
                                                                        
                            
          
     

           
                          
                          
                   
                                                                     
                            
          
                   
                                                                        
                            
          
     

           
                          
                              
                   
                                                                     
                                        
          
                   
                                                                        
                                        
          
     

           
                         
                               
                   
                                                                     
                                        
          
                   
                                                                        
                                        
          
     

           
                              
                                        
                   
                                                                     
                                                                
          
                   
                                                                        
                                                                
          
     

           
                             
                                  
                   
                                                                     
                                                                
          
                   
                                                                        
                                                                
          
     

           
                          
                                       
                   
                                                                     
                                        
          
                   
                                                                        
                                        
          
     

           
                           
                                       
                   
                                                                     
                                                                
          
                   
                                                                        
                                                                
          
     

           
                         
                     
                   
                                                                     
                      
          
                   
                                                                        
                      
          
     

           
                           
                                                
                   
                                                                     
                 
                                                                                                   
                                                                                                   
                                                   
             
          
                   
                                                                        
                 
                                                                                                   
                                                                                                   
                                                   
             
          
     

           
                                 
                   
                   
                                                                     
                                              
          
                   
                                                                        
                                              
          
     

           
                                
                                  
                   
                                                                     
                                              
          
                   
                                                                        
                                              
          
     

           
                               
                                          
                   
                                                                     
                                              
          
                   
                                                                        
                                              
          
     

           
                                 
                                                       
                   
                                                                     
                 
                              
                              
                              
                              
                          
             
          
                   
                                                                        
                 
                              
                              
                              
                              
                          
             
          
     

           
                                
                                                            
                   
                                                                     
                 
                              
                              
                              
                              
                          
             
          
                   
                                                                        
                 
                              
                              
                              
                              
                          
             
          
     

           
                                
                 
                          
                       
                       
                       
                       
          
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                               
                 
                        
                        
                        
                        
                        
          
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                                    
                 
                                    
                                 
                                 
                                 
                                 
          
                   
                                                                     
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                                   
                 
                              
                           
                           
                           
                           
          
                   
                                                                     
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                                
                                       

                                                    
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                                 
                                       

                                                    
                   
                                                                     
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                               
                                                 
                   
                                                                     
                                              
          
                   
                                                                        
                                              
          
     

           
                                 
                                                             
                   
                                                                     
                 
                                          
                                                
                                    
                                          
                                                      
                              
                                          
                                                      
                              
                                          
                                          
                                          
                                                               
             
          
                   
                                                                        
                 
                                          
                                                
                                    
                                          
                                                      
                              
                                          
                                                      
                              
                                          
                                          
                                          
                                                               
             
          
     

           
                                   
                                      
                   
                                                                     
                 
                                          
                                            
             
          
                   
                                                                        
                 
                                          
                                            
             
          
     

           
                                  
                                              
                   
                                                                     
                 
                                          
                                            
             
          
                   
                                                                        
                 
                                          
                                            
             
          
     

           
                                    
                                                           
                   
                                                                     
                 
                                          
                              
                              
                              
                              
                          
             
          
                   
                                                                        
                 
                                          
                              
                              
                              
                              
                          
             
          
     

           
                                   
                                                                
                   
                                                                     
                 
                                          
                              
                              
                              
                              
                          
             
          
                   
                                                                        
                 
                                          
                              
                              
                              
                              
                          
             
          
     

           
                                   
                     
                          
                       
                       
                       
                       
          
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                                  
                     
                        
                        
                        
                        
                        
          
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                                       
                     
                                    
                                 
                                 
                                 
                                 
          
                   
                                                                     
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                                      
                     
                              
                           
                           
                           
                           
          
                   
                                                                     
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                                   
                                       

                                                        
                   
                                                                     
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
                   
                                                                        
                 
                                          
                                          
                                          
                                          
                                          
                                       
             
          
     

           
                                    
                                       

                                                        
                   
                                                                     
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
                   
                                                                        
                 
                                          
                                          
                                                                  
                                                                  
                                                                  
                                                                  
                                                               
             
          
     

           
                                  
                                                     
                   
                                                                     
                 
                                          
                                            
             
          
                   
                                                                        
                 
                                          
                                            
             
          
     

           
                                    
                                                                 
                   
                                                                     
                 
                                          
                                          
                                                
                                    
                                          
                                                      
                              
                                          
                                                      
                              
                                          
                                          
                                          
                                                               
             
          
                   
                                                                        
                 
                                          
                                          
                                                
                                    
                                          
                                                      
                              
                                          
                                                      
                              
                                          
                                          
                                          
                                                               
             
          
     
 
