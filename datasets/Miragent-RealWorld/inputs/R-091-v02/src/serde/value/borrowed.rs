mod de;
mod se;

use crate::{BorrowedValue, Result};
use serde_ext::de::Deserialize;

        
                              
                                                     
     
             
 
                                                 
 
  

pub fn from_value<'de, T>(value: BorrowedValue<'de>) -> Result<T>
where
    T: Deserialize<'de>,
{
    T::deserialize(value)
}
