use {Result, Tape};

macro_rules! reject(() => (raise!("found a malformed number")));

pub fn read<T: Tape>(tape: &mut T) -> Result<f32> {
    fn relative_code(first: u8, base: i32) -> i32 {
        first as i32 - base
    }
    let first = tape.take::<u8>()?;
    Ok(match first {
        0x20...0xf6 => (relative_code(first, 139)) as f32,
        0xf7...0xfa => ((relative_code(first, 247)) * 256 + tape.take::<u8>()? as i32 + 108) as f32,
        0xfb...0xfe => (-(relative_code(first, 251)) * 256 - tape.take::<u8>()? as i32 - 108) as f32,
        0x1c => tape.take::<u16>()? as i16 as i32 as f32,
        0x1d => tape.take::<u32>()? as i32 as f32,
        0x1e => parse_real(tape)?,
        _ => reject!(),
    })
}

fn parse_real<T: Tape>(tape: &mut T) -> Result<f32> {
    let mut buffer = String::new();
    let mut byte = 0;
    let mut high = true;
    loop {
        let nibble = match high {
            true => {
                byte = tape.take::<u8>()?;
                byte >> 4
            }
            false => byte & 0x0f,
        };
        high = !high;
        match nibble {
            0...9 => buffer.push(('0' as u8 + nibble) as char),
            0x0a => buffer.push('.'),
            0x0b => buffer.push('e'),
            0x0c => buffer.push_str("e-"),
            0x0e => buffer.push('-'),
            0x0f => break,
            _ => reject!(),
        }
    }
    match buffer.parse() {
        Ok(value) => Ok(value),
        _ => reject!(),
    }
}

            
           
                        

           
                  
                                                                                     

                                               
                                  

                                               
                                    

                                               
                                     

                                                     
                                     

                                                     
                                      

                                                           
                                      

                                                           
                                       

                                                                       
                                       

                                                                       
                                        
     

           
               
                                                                              

                                                                       
                                      

                                                                                         
                                                           
     
 
