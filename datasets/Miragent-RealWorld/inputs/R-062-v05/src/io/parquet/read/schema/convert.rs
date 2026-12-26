// Convert a parquet schema into Arrow schema
use parquet2::{
    metadata::{KeyValue, SchemaDescriptor},
    schema::{
        types::{
            BasicTypeInfo, GroupConvertedType, LogicalType, ParquetType, PhysicalType,
            PrimitiveConvertedType, TimeUnit as ParquetTimeUnit, TimestampType,
        },
        Repetition,
    },
};

use crate::datatypes::{DataType, Field, IntervalUnit, Metadata, Schema, TimeUnit};
use crate::error::{ArrowError, Result};

fn parse_key_value_metadata(key_value_metadata: &Option<Vec<KeyValue>>) -> Option<Metadata> {
    key_value_metadata.as_ref().and_then(|key_values| {
        let map: Metadata = key_values
            .iter()
            .filter_map(|kv| {
                kv.value
                    .as_ref()
                    .map(|value| (kv.key.clone(), value.clone()))
            })
            .collect();

        if map.is_empty() {
            None
        } else {
            Some(map)
        }
    })
}

/// Convert parquet schema to arrow schema
pub fn parquet_to_arrow_schema(
    schema: &SchemaDescriptor,
    key_value_metadata: &Option<Vec<KeyValue>>,
) -> Result<Schema> {
    let metadata = parse_key_value_metadata(key_value_metadata).unwrap_or_default();

    schema
        .fields()
        .iter()
        .map(to_field)
        .filter_map(|x| x.transpose())
        .collect::<Result<Vec<_>>>()
        .map(|fields| Schema { fields, metadata })
}

pub fn from_int32(
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> Result<DataType> {
    match (logical_type, converted_type) {
        (None, None) => Ok(DataType::Int32),
        (Some(LogicalType::INTEGER(t)), _) => match (t.bit_width, t.is_signed) {
            (8, true) => Ok(DataType::Int8),
            (16, true) => Ok(DataType::Int16),
            (32, true) => Ok(DataType::Int32),
            (8, false) => Ok(DataType::UInt8),
            (16, false) => Ok(DataType::UInt16),
            (32, false) => Ok(DataType::UInt32),
            _ => Err(ArrowError::ExternalFormat(format!(
                "Cannot create INT32 physical type from {:?}",
                t
            ))),
        },
        (Some(LogicalType::DECIMAL(t)), _) => {
            Ok(DataType::Decimal(t.precision as usize, t.scale as usize))
        }
        (Some(LogicalType::DATE(_)), _) => Ok(DataType::Date32),
        (Some(LogicalType::TIME(t)), _) => match t.unit {
            ParquetTimeUnit::MILLIS(_) => Ok(DataType::Time32(TimeUnit::Millisecond)),
            _ => Err(ArrowError::ExternalFormat(format!(
                "Cannot create INT32 physical type from {:?}",
                t.unit
            ))),
        },
        (None, Some(PrimitiveConvertedType::Uint8)) => Ok(DataType::UInt8),
        (None, Some(PrimitiveConvertedType::Uint16)) => Ok(DataType::UInt16),
        (None, Some(PrimitiveConvertedType::Uint32)) => Ok(DataType::UInt32),
        (None, Some(PrimitiveConvertedType::Int8)) => Ok(DataType::Int8),
        (None, Some(PrimitiveConvertedType::Int16)) => Ok(DataType::Int16),
        (None, Some(PrimitiveConvertedType::Int32)) => Ok(DataType::Int32),
        (None, Some(PrimitiveConvertedType::Date)) => Ok(DataType::Date32),
        (None, Some(PrimitiveConvertedType::TimeMillis)) => {
            Ok(DataType::Time32(TimeUnit::Millisecond))
        }
        (None, Some(PrimitiveConvertedType::Decimal(precision, scale))) => {
            Ok(DataType::Decimal(*precision as usize, *scale as usize))
        }
        (logical, converted) => Err(ArrowError::ExternalFormat(format!(
            "Unable to convert parquet INT32 logical type {:?} or converted type {:?}",
            logical, converted
        ))),
    }
}

pub fn from_int64(
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> Result<DataType> {
    Ok(match (converted_type, logical_type) {
        (None, None) => DataType::Int64,
        (_, Some(LogicalType::INTEGER(t))) if t.bit_width == 64 => match t.is_signed {
            true => DataType::Int64,
            false => DataType::UInt64,
        },
        (Some(PrimitiveConvertedType::Int64), None) => DataType::Int64,
        (Some(PrimitiveConvertedType::Uint64), None) => DataType::UInt64,
        (
            _,
            Some(LogicalType::TIMESTAMP(TimestampType {
                is_adjusted_to_u_t_c,
                unit,
            })),
        ) => {
            let timezone = if *is_adjusted_to_u_t_c {
                                                                                       
                // A TIMESTAMP with isAdjustedToUTC=true is defined as [...] elapsed since the Unix epoch
                Some("+00:00".to_string())
            } else {
                // PARQUET:
                                                                                       
                // A TIMESTAMP with isAdjustedToUTC=false represents [...] such
                // timestamps should always be displayed the same way, regardless of the local time zone in effect
                // ARROW:
                                                                                       
                // If the time zone is null or equal to an empty string, the data is "time
                // zone naive" and shall be displayed *as is* to the user, not localized
                // to the locale of the user.
                None
            };

            match unit {
                ParquetTimeUnit::MILLIS(_) => DataType::Timestamp(TimeUnit::Millisecond, timezone),
                ParquetTimeUnit::MICROS(_) => DataType::Timestamp(TimeUnit::Microsecond, timezone),
                ParquetTimeUnit::NANOS(_) => DataType::Timestamp(TimeUnit::Nanosecond, timezone),
            }
        }
                                                                               
        // *Backward compatibility:*
        // TIME_MILLIS | TimeType (isAdjustedToUTC = true, unit = MILLIS)
        // TIME_MICROS | TimeType (isAdjustedToUTC = true, unit = MICROS)
        (Some(PrimitiveConvertedType::TimeMillis), None) => DataType::Time32(TimeUnit::Millisecond),
        (Some(PrimitiveConvertedType::TimeMicros), None) => DataType::Time64(TimeUnit::Microsecond),
        (Some(PrimitiveConvertedType::TimestampMillis), None) => {
            DataType::Timestamp(TimeUnit::Millisecond, None)
        }
        (Some(PrimitiveConvertedType::TimestampMicros), None) => {
            DataType::Timestamp(TimeUnit::Microsecond, None)
        }
        (_, Some(LogicalType::TIME(t))) => match t.unit {
            ParquetTimeUnit::MILLIS(_) => {
                return Err(ArrowError::ExternalFormat(
                    "Cannot create INT64 from MILLIS time unit".to_string(),
                ))
            }
            ParquetTimeUnit::MICROS(_) => DataType::Time64(TimeUnit::Microsecond),
            ParquetTimeUnit::NANOS(_) => DataType::Time64(TimeUnit::Nanosecond),
        },
        (Some(PrimitiveConvertedType::Decimal(precision, scale)), _) => {
            DataType::Decimal(*precision as usize, *scale as usize)
        }
        (c, l) => {
            return Err(ArrowError::NotYetImplemented(format!(
                "The conversion of (Int64, {:?}, {:?}) to arrow still not implemented",
                c, l
            )))
        }
    })
}

pub fn from_byte_array(
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> Result<DataType> {
    match (logical_type, converted_type) {
        (Some(LogicalType::STRING(_)), _) => Ok(DataType::Utf8),
        (Some(LogicalType::JSON(_)), _) => Ok(DataType::Binary),
        (Some(LogicalType::BSON(_)), _) => Ok(DataType::Binary),
        (Some(LogicalType::ENUM(_)), _) => Ok(DataType::Binary),
        (None, None) => Ok(DataType::Binary),
        (None, Some(PrimitiveConvertedType::Json)) => Ok(DataType::Binary),
        (None, Some(PrimitiveConvertedType::Bson)) => Ok(DataType::Binary),
        (None, Some(PrimitiveConvertedType::Enum)) => Ok(DataType::Binary),
        (None, Some(PrimitiveConvertedType::Utf8)) => Ok(DataType::Utf8),
        (logical, converted) => Err(ArrowError::ExternalFormat(format!(
            "Unable to convert parquet BYTE_ARRAY logical type {:?} or converted type {:?}",
            logical, converted
        ))),
    }
}

pub fn from_fixed_len_byte_array(
    length: &i32,
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> DataType {
    match (logical_type, converted_type) {
        (Some(LogicalType::DECIMAL(t)), _) => {
            DataType::Decimal(t.precision as usize, t.scale as usize)
        }
        (None, Some(PrimitiveConvertedType::Decimal(precision, scale))) => {
            DataType::Decimal(*precision as usize, *scale as usize)
        }
        (None, Some(PrimitiveConvertedType::Interval)) => {
            // There is currently no reliable way of determining which IntervalUnit
            // to return. Thus without the original Arrow schema, the results
            // would be incorrect if all 12 bytes of the interval are populated
            DataType::Interval(IntervalUnit::DayTime)
        }
        _ => DataType::FixedSizeBinary(*length as usize),
    }
}

/// Converting parquet primitive type to arrow data type.
fn to_primitive_type_inner(
    physical_type: &PhysicalType,
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> Result<DataType> {
    match physical_type {
        PhysicalType::Boolean => Ok(DataType::Boolean),
        PhysicalType::Int32 => from_int32(logical_type, converted_type),
        PhysicalType::Int64 => from_int64(logical_type, converted_type),
        PhysicalType::Int96 => Ok(DataType::Timestamp(TimeUnit::Nanosecond, None)),
        PhysicalType::Float => Ok(DataType::Float32),
        PhysicalType::Double => Ok(DataType::Float64),
        PhysicalType::ByteArray => from_byte_array(logical_type, converted_type),
        PhysicalType::FixedLenByteArray(length) => Ok(from_fixed_len_byte_array(
            length,
            logical_type,
            converted_type,
        )),
    }
}

/// Entry point for converting parquet primitive type to arrow type.
///
/// This function takes care of repetition.
fn to_primitive_type(
    basic_info: &BasicTypeInfo,
    physical_type: &PhysicalType,
    logical_type: &Option<LogicalType>,
    converted_type: &Option<PrimitiveConvertedType>,
) -> Result<Option<DataType>> {
    to_primitive_type_inner(physical_type, logical_type, converted_type).map(|dt| {
        Some(if basic_info.repetition() == &Repetition::Repeated {
            DataType::List(Box::new(Field::new(
                basic_info.name(),
                dt,
                is_nullable(basic_info),
            )))
        } else {
            dt
        })
    })
}

/// Converting parquet primitive type to arrow data type.
fn to_group_type_inner(
    logical_type: &Option<LogicalType>,
    converted_type: &Option<GroupConvertedType>,
    fields: &[ParquetType],
    parent_name: &str,
) -> Result<Option<DataType>> {
    match (logical_type, converted_type) {
        (Some(LogicalType::LIST(_)), _) => to_list(fields, parent_name),
        (None, Some(GroupConvertedType::List)) => to_list(fields, parent_name),
        _ => to_struct(fields),
    }
}

/// Converts a parquet group type to arrow struct.
fn to_struct(fields: &[ParquetType]) -> Result<Option<DataType>> {
    fields
        .iter()
        .map(to_field)
        .collect::<Result<Vec<Option<Field>>>>()
        .map(|result| result.into_iter().flatten().collect::<Vec<Field>>())
        .map(|fields| {
            if fields.is_empty() {
                None
            } else {
                Some(DataType::Struct(fields))
            }
        })
}

/// Entry point for converting parquet group type.
///
/// This function takes care of logical type and repetition.
fn to_group_type(
    basic_info: &BasicTypeInfo,
    logical_type: &Option<LogicalType>,
    converted_type: &Option<GroupConvertedType>,
    fields: &[ParquetType],
    parent_name: &str,
) -> Result<Option<DataType>> {
    if basic_info.repetition() == &Repetition::Repeated {
        to_struct(fields).map(|opt| {
            opt.map(|dt| {
                DataType::List(Box::new(Field::new(
                    basic_info.name(),
                    dt,
                    is_nullable(basic_info),
                )))
            })
        })
    } else {
        to_group_type_inner(logical_type, converted_type, fields, parent_name)
    }
}

/// Checks whether this schema is nullable.
pub(crate) fn is_nullable(basic_info: &BasicTypeInfo) -> bool {
    match basic_info.repetition() {
        Repetition::Optional => true,
        Repetition::Repeated => true,
        Repetition::Required => false,
    }
}

/// Converts parquet schema to arrow field.
fn to_field(type_: &ParquetType) -> Result<Option<Field>> {
    to_data_type(type_).map(|opt| {
        opt.map(|dt| {
            Field::new(
                type_.get_basic_info().name(),
                dt,
                is_nullable(type_.get_basic_info()),
            )
        })
    })
}

/// Converts a parquet list to arrow list.
///
/// To fully understand this algorithm, please refer to
                                                                                        
fn to_list(fields: &[ParquetType], parent_name: &str) -> Result<Option<DataType>> {
    let list_item = fields.first().unwrap();

    let item_type = match list_item {
        ParquetType::PrimitiveType {
            basic_info,
            physical_type,
            logical_type,
            converted_type,
            ..
        } => {
            if basic_info.repetition() == &Repetition::Repeated {
                to_primitive_type_inner(physical_type, logical_type, converted_type).map(Some)
            } else {
                Err(ArrowError::ExternalFormat(
                    "PrimitiveArray element type of list must be repeated.".to_string(),
                ))
            }
        }
        ParquetType::GroupType { fields, .. } => {
            if fields.len() == 1
                && list_item.name() != "array"
                && list_item.name() != format!("{}_tuple", parent_name)
            {
                let nested_item = fields.first().unwrap();
                to_data_type(nested_item)
            } else {
                to_struct(fields)
            }
        }
    };

    // Check that the name of the list child is "list", in which case we
    // get the child nullability and name (normally "element") from the nested
    // group type.
    // Without this step, the child incorrectly inherits the parent's optionality
    let (list_item_name, item_is_optional) = match list_item {
        ParquetType::GroupType {
            basic_info, fields, ..
        } if basic_info.name() == "list" && fields.len() == 1 => {
            let field = fields.first().unwrap();
            (
                field.name(),
                field.get_basic_info().repetition() != &Repetition::Required,
            )
        }
        _ => (
            list_item.name(),
            list_item.get_basic_info().repetition() != &Repetition::Required,
        ),
    };

    item_type.map(|opt| {
        opt.map(|dt| DataType::List(Box::new(Field::new(list_item_name, dt, item_is_optional))))
    })
}

/// Converts parquet schema to arrow data type.
///
/// This function discards schema name.
///
/// If this schema is a primitive type and not included in the leaves, the result is
/// Ok(None).
///
/// If this schema is a group type and none of its children is reserved in the
/// conversion, the result is Ok(None).
pub(crate) fn to_data_type(type_: &ParquetType) -> Result<Option<DataType>> {
    match type_ {
        ParquetType::PrimitiveType {
            basic_info,
            physical_type,
            logical_type,
            converted_type,
        } => to_primitive_type(basic_info, physical_type, logical_type, converted_type),
        ParquetType::GroupType {
            basic_info,
            logical_type,
            converted_type,
            fields,
        } => to_group_type(
            basic_info,
            logical_type,
            converted_type,
            fields,
            basic_info.name(),
        ),
    }
}

            
           
                 

                                                      
                             

           
                                             
                       
                             
                                     
                                           
                                            
                                                      
                                                        
                                   
                                    
                                    
                                   
                                           
                                               
         
          
                         
                                                            
                                                      
                                                        
                                                        
                                                          
                                                        
                                                        
                                                          
                                                         
                                                       
                                                         
          

                                                                          
                                                                                      

                                                            
              
     

           
                                               
                       
                             
                                       
                                                            
         
          
                            
                                                          
                                                                             
          

                                                                          
                                                                                      

                                                            
              
     

           
                                              
                       
                             
                                     
                                        
         
          
                         
                                                            
                                                      
          

                                                                          
                                                                                      

                                                            
              
     

           
                                           
                                          

                                                                          
                            
                             
                                         
                                 
                                             
             
           
                                         
                                 
                                             
             
           
                                                 
                                 
                                             
                                     
                                         
                 
               
             
           
                                         
                                    
                                         
             
           
                                         
                                   
           
                                         
                                    
                                         
                                 
             
           
                                         
                                  
                                         
             

           
                                         
                                          
                                         
             
           
                              
         
          

                                                             
                                          
                                  
                                              
              
            
         
                                         
                          
                                                                                      
                      
               
         

                                                             
                                          
                                  
                                              
              
            
         
                                         
                          
                                                                                       
                     
               
         

                                                                                
          
                                 
                                                  
                                  
                                              
                                      
                                          
                  
                
              
            
         
                                  
                                                                                        
                                         
                                  
                                                                                         
                     
               
         

                                                             
                                          
                                     
                                          
               
            
         
                                         
                          
                                                                                      
                     
               
         

                                                              
                                          
                                    
            
         
                                         
                          
                                                                                       
                     
               
         

                                                                             
                                          
                                     
                                          
                                  
               
            
         
                                                     
                                                         
                                                          
               
                                         
                          
                                                                                    
                     
               
         

                                                                       
                                          
                                   
                                          
               
            
                                             
         
                                                                                                
                                         
                          
                                                                                  
                     
               
         

                                                                       
                                          
                                           
                                          
               
            
                                                   
         
                                                                                                
                                         
                          
                                                                                          
                     
               
         

                                                                             
                                     
         
                                         
                       
                                                                                    
                     
               
         

                                                                               
                                                                                      

                                                                
              
     

           
                                                   
                                          

                            
                             
                                          
                                 
                                             
             
           
                                          
                                 
                                             
             
           
                                          
                                 
                                             
             
           
         
          

                                                             
                                           
                                  
                                              
              
            
         
                                         
                           
                                                                                      
                      
               
         

                                                             
                                           
                                  
                                              
              
            
         
                                         
                           
                                                                                       
                     
               
         

                                                             
                                           
                                  
                                              
              
            
         
                                         
                           
                                                                                       
                      
               
         

                                                                               
                                                                                      

                                                                
              
     

           
                                           
                                          
         
                                     
                                                              
                                                            
              
                                                                                             
                                             

                                                                          
                                           
         

                            
                             
                                 
                                   
                                 
           
                               
         
          

                                                                               
                                                                                      

                                                                
              
     

           
                                                    
                                          
         
                                                                          

                                              
                             
                                                   
                                 
                                                                                       
                         
                    
                     
              

                                              
                             
                                                   
                                 
                                          
                                                                   
                                         
                       
                         
                    
                     
              
                                                
         

                            
                             
                               
                                     
                                 
                                       
                                   
             
           
         
          

                                                                               
                                                                                      

                                                                
              
     

           
                                                  
                            
                             
                                     
                                           
                                                      
                                            
                                                        
                                   
                                   
                                    
                                   
                                           
                                   
                                               
                                                      
                                                      
                                                           
                                                         
                                                         
                                                             
         
          
                                
                                                            
                                                      
                                                        
                                                        
                                                          
                                                        
                                                        
                                                          
                                                         
                                                       
                       
                        
                                                                                       
                     
              
                                                       
                                                                                    
                                                                                    
                                                                                  
                       
                           
                                                                 
                     
              
                       
                           
                                                                 
                      
              
                       
                          
                                                                                      
                      
              
          

                                                                               
                                                                                      

                                                                
              
     

           
                                                  
                            
                              
                                     
                                           
                                                      
                                   
                                   
                                    
                                   
                                             
                                           
                                     
                                             
                 
             
                                                    
                                     
                                             
                 
             
                                               
                                                             
                                                      
                                                         
                                                                
                                   
                                       
                                                          
                                               
                                         
                                               
                     
                 
             
                                                         
         
          

                                
                                                            
                                                      
                                                        
                                                        
                                                        
                                                          
                                                         
                                                       
                       
                        
                                                                                         
                     
              
                       
                                 
                                                                                          
                      
              
                                                       
                                                                                    
                                                                                    
                       
                           
                                                                 
                     
              
                       
                           
                                                                 
                      
              
                       
                         
                                      
                                                                  
                                                                  
                               
                                
                                                                                               
                              
                      
                   
                      
              
                                                                    
          

                                                                               
                                                                                      

                                                                
              
     

           
                                      
                            
                             
                                             
         
          
                                                                               

                                      
                                                                    
                                                  
          

                                    
                                                                                 

                                                    
                                                                     

                                                                       
              
     
 
