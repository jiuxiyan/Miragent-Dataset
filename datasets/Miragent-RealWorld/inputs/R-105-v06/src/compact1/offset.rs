use std::mem;

use {Result, Tape, Walue};

              
#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct Offset(pub u32);

                   
pub type OffsetSize = u8;

impl From<Offset> for u32 {
    #[inline]
    fn from(offset: Offset) -> u32 {
        offset.0
    }
}

impl Walue for Offset {
    type Parameter = OffsetSize;

    fn read<T: Tape>(tape: &mut T, size: OffsetSize) -> Result<Self> {
        #[cfg(target_endian = "big")]
        macro_rules! assemble(($hi:expr, $me:expr, $lo:expr) => ([0, $hi, $me, $lo]));
        #[cfg(target_endian = "little")]
        macro_rules! assemble(($hi:expr, $me:expr, $lo:expr) => ([$lo, $me, $hi, 0]));
        Ok(Offset(match size {
            1 => tape.take::<u8>()? as u32,
            2 => tape.take::<u16>()? as u32,
            3 => {
                let trio_outcome = tape.take();
                let trio: [u8; 3] = trio_outcome?;
                unsafe { mem::transmute::<_, u32>(assemble!(trio[0], trio[1], trio[2])) }
            }
            4 => tape.take::<u32>()?,
            _ => raise!("found a malformed offset"),
        }))
    }
}

            
           
                        

              
                         

           
               
                                                                        

                                                                        
                                                                          
                                                                            
                                                                              
     
 
