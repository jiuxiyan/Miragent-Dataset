                                          
                                                                                
   
        
   
                                  
   
                                       
                                       
                                       
                                       
   
                                                                                               
                                                                                                        
                                      
                                                                                                         
                                                                                                 
   
                                                                                         
                                                                           
   
                                                                                                                         
   
                                                                                                                                         
use crate::blockcipher::{
    Sm4,
    Aes128, Aes192, Aes256,
    Camellia128, Camellia192, Camellia256,
    Aria128, Aria192, Aria256,
};


#[derive(Debug, Clone, Copy)]
struct Bits(pub u8);

impl Bits {
    pub fn bit(&self, pos: usize) -> bool {
        assert!(pos < 8);
        let pos = 8 - pos - 1;
        self.0 & 1 << pos != 0
    }

    pub fn set_bit(&mut self, pos: usize, val: bool) {
        assert!(pos < 8);
        let pos = 8 - pos - 1;
        self.0 ^= (0u8.wrapping_sub(val as u8) ^ self.0) & 1 << pos;
    }

    pub fn bit_xor(&mut self, pos: usize, other: u8) {
        let a = self.bit(pos);
        let b = Bits(other).bit(0);
        if a != b {
            self.set_bit(pos, true);
        } else {
            self.set_bit(pos, false);
        }
    }
}

fn left_shift_1(bytes: &mut [u8], bit: bool) {
    let mut last_bit = if bit { 0b0000_0001 } else { 0b0000_0000 };
    for byte in bytes.iter_mut().rev() {
        let b = (*byte & 0b1000_0000) >> 7;
        *byte <<= 1;
        *byte |= last_bit;
        last_bit = b;
    }
}


                                                                                                          
                                                                                                                             
   
                                                                                                                           
                                                                                                   
macro_rules! impl_block_cipher_with_cfb64_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const IV_LEN: usize    = $cipher::BLOCK_LEN;
            pub const B: usize = Self::BLOCK_LEN * 8;                            
            pub const S: usize = 64;                                                          
            const SEGMENTS_LEN: usize = Self::S / 8;           


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                assert!(Self::S <= Self::B);

                let cipher = $cipher::new(key);
                
                Self { cipher }
            }
            
            pub fn encrypt(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);
                assert_eq!(segments.len() * 8 % Self::S, 0);
                if segments.len() < Self::SEGMENTS_LEN {
                    return ();
                }

                let mut last_input_block = iv.clone();
                let mut last_segment = [0u8; Self::SEGMENTS_LEN];           

                                     
                let mut output_block = last_input_block.clone();
                self.cipher.encrypt(&mut output_block);
                for i in 0..Self::SEGMENTS_LEN {
                    segments[i] ^= output_block[i];
                    last_segment[i]  = segments[i];
                }

                let data = &mut segments[Self::SEGMENTS_LEN..];
                for segment in data.chunks_mut(Self::SEGMENTS_LEN) {
                    let mut tmp = [0u8; Self::BLOCK_LEN];
                    tmp[0..Self::BLOCK_LEN - Self::SEGMENTS_LEN].copy_from_slice(&last_input_block[Self::SEGMENTS_LEN..]);
                    tmp[Self::BLOCK_LEN - Self::SEGMENTS_LEN..].copy_from_slice(&last_segment);
                    last_input_block = tmp;

                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);
                    for i in 0..Self::S / 8 {
                        segment[i] ^= output_block[i];
                        last_segment[i] = segment[i];
                    }
                }
            }

            pub fn decrypt(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);
                assert_eq!(segments.len() * 8 % Self::S, 0);
                if segments.len() < Self::SEGMENTS_LEN {
                    return ();
                }

                let mut last_input_block = iv.clone();
                let mut last_segment = [0u8; Self::S / 8];

                                     
                let mut output_block = last_input_block.clone();
                self.cipher.encrypt(&mut output_block);
                for i in 0..Self::SEGMENTS_LEN {
                    last_segment[i] = segments[i];
                    segments[i] ^= output_block[i];
                }

                let data = &mut segments[Self::SEGMENTS_LEN..];
                for segment in data.chunks_mut(Self::SEGMENTS_LEN) {
                    let mut tmp = [0u8; Self::BLOCK_LEN];
                    tmp[0..Self::BLOCK_LEN - Self::SEGMENTS_LEN].copy_from_slice(&last_input_block[Self::SEGMENTS_LEN..]);
                    tmp[Self::BLOCK_LEN - Self::SEGMENTS_LEN..].copy_from_slice(&last_segment);
                    last_input_block = tmp;

                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);
                    for i in 0..Self::S / 8 {
                        last_segment[i] = segment[i];
                        segment[i] ^= output_block[i];
                    }
                }
            }
        }
    }
}

macro_rules! impl_block_cipher_with_cfb1_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const IV_LEN: usize    = $cipher::BLOCK_LEN;
            pub const B: usize = Self::BLOCK_LEN * 8;                            
            pub const S: usize = 1;                                                           


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                assert!(Self::S <= Self::B);
                assert!(Self::BLOCK_LEN <= 16);

                let cipher = $cipher::new(key);
                
                Self { cipher }
            }

            pub fn encrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                #[allow(unused_assignments)]
                let mut last_segment = false;
                let mut last_input_block = iv.clone();

                for i in 0..segments.len() {
                    for bit_pos in 0..8 {
                        let mut keystream = last_input_block.clone();
                        self.cipher.encrypt(&mut keystream);

                        let mut byte_bits = Bits(segments[i]);
                        byte_bits.bit_xor(bit_pos, keystream[0]);
                        last_segment = byte_bits.bit(bit_pos);
                        segments[i] = byte_bits.0;

                                            
                        left_shift_1(&mut last_input_block, last_segment);
                    }
                }
            }

            pub fn decrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                #[allow(unused_assignments)]
                let mut last_segment = false;
                let mut last_input_block = iv.clone();

                for i in 0..segments.len() {
                    for bit_pos in 0..8 {
                        let mut keystream = last_input_block.clone();
                        self.cipher.encrypt(&mut keystream);

                        let mut byte_bits = Bits(segments[i]);
                        last_segment = byte_bits.bit(bit_pos);
                        byte_bits.bit_xor(bit_pos, keystream[0]);
                        segments[i] = byte_bits.0;

                                            
                        left_shift_1(&mut last_input_block, last_segment);
                    }
                }
            }
        }
    }
}

macro_rules! impl_block_cipher_with_cfb8_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const IV_LEN: usize    = $cipher::BLOCK_LEN;
            pub const B: usize = Self::BLOCK_LEN * 8;                            
            pub const S: usize = 8;                                                           
            

            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                assert!(Self::S <= Self::B);

                let cipher = $cipher::new(key);

                Self { cipher }
            }
            
            pub fn encrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                #[allow(unused_assignments)]
                let mut last_segment = 0u8;
                let mut last_input_block = iv.clone();

                for i in 0..segments.len() {
                    let mut keystream = last_input_block.clone();
                    self.cipher.encrypt(&mut keystream);

                    segments[i] ^= keystream[0];
                    last_segment = segments[i];

                                        
                    let mut tmp = [0u8; Self::BLOCK_LEN];
                    tmp[0..Self::BLOCK_LEN - 1].copy_from_slice(&last_input_block[1..]);
                    tmp[Self::BLOCK_LEN - 1] = last_segment;
                    last_input_block = tmp;
                }
            }

            pub fn decrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                #[allow(unused_assignments)]
                let mut last_segment = 0u8;
                let mut last_input_block = iv.clone();

                for i in 0..segments.len() {
                    let mut keystream = last_input_block.clone();
                    self.cipher.encrypt(&mut keystream);

                    last_segment = segments[i];
                    segments[i] ^= keystream[0];

                                        
                    let mut tmp = [0u8; Self::BLOCK_LEN];
                    tmp[0..Self::BLOCK_LEN - 1].copy_from_slice(&last_input_block[1..]);
                    tmp[Self::BLOCK_LEN - 1] = last_segment;
                    last_input_block = tmp;
                }
            }
        }
    }
}

macro_rules! impl_block_cipher_with_cfb128_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const IV_LEN: usize    = $cipher::BLOCK_LEN;
            pub const B: usize = Self::BLOCK_LEN * 8;                            
            pub const S: usize = 128;                                                         


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                assert!(Self::S <= Self::B);

                let cipher = $cipher::new(key);
                
                Self { cipher }
            }
            
            pub fn encrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                let mut last_input_block = iv.clone();

                for segment in segments.chunks_mut(Self::BLOCK_LEN) {
                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);

                    for i in 0..segment.len() {
                        segment[i] ^= output_block[i];
                        last_input_block[i] = segment[i];
                    }
                }
            }

            pub fn decrypt_slice(&self, iv: &[u8; Self::IV_LEN], segments: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                let mut last_input_block = iv.clone();

                for segment in segments.chunks_mut(Self::BLOCK_LEN) {
                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);

                    for i in 0..segment.len() {
                        last_input_block[i] = segment[i];
                        segment[i] ^= output_block[i];
                    }
                }
            }
        }
    }
}

impl_block_cipher_with_cfb1_mode!(Sm4Cfb1, Sm4);
impl_block_cipher_with_cfb1_mode!(Aes128Cfb1, Aes128);
impl_block_cipher_with_cfb1_mode!(Aes192Cfb1, Aes192);
impl_block_cipher_with_cfb1_mode!(Aes256Cfb1, Aes256);
impl_block_cipher_with_cfb1_mode!(Camellia128Cfb1, Camellia128);
impl_block_cipher_with_cfb1_mode!(Camellia192Cfb1, Camellia192);
impl_block_cipher_with_cfb1_mode!(Camellia256Cfb1, Camellia256);
impl_block_cipher_with_cfb1_mode!(Aria128Cfb1, Aria128);
impl_block_cipher_with_cfb1_mode!(Aria192Cfb1, Aria192);
impl_block_cipher_with_cfb1_mode!(Aria256Cfb1, Aria256);


impl_block_cipher_with_cfb8_mode!(Sm4Cfb8, Sm4);
impl_block_cipher_with_cfb8_mode!(Aes128Cfb8, Aes128);
impl_block_cipher_with_cfb8_mode!(Aes192Cfb8, Aes192);
impl_block_cipher_with_cfb8_mode!(Aes256Cfb8, Aes256);
impl_block_cipher_with_cfb8_mode!(Camellia128Cfb8, Camellia128);
impl_block_cipher_with_cfb8_mode!(Camellia192Cfb8, Camellia192);
impl_block_cipher_with_cfb8_mode!(Camellia256Cfb8, Camellia256);
impl_block_cipher_with_cfb8_mode!(Aria128Cfb8, Aria128);
impl_block_cipher_with_cfb8_mode!(Aria192Cfb8, Aria192);
impl_block_cipher_with_cfb8_mode!(Aria256Cfb8, Aria256);

impl_block_cipher_with_cfb64_mode!(Sm4Cfb64, Sm4);
impl_block_cipher_with_cfb64_mode!(Aes128Cfb64, Aes128);
impl_block_cipher_with_cfb64_mode!(Aes192Cfb64, Aes192);
impl_block_cipher_with_cfb64_mode!(Aes256Cfb64, Aes256);
impl_block_cipher_with_cfb64_mode!(Camellia128Cfb64, Camellia128);
impl_block_cipher_with_cfb64_mode!(Camellia192Cfb64, Camellia192);
impl_block_cipher_with_cfb64_mode!(Camellia256Cfb64, Camellia256);
impl_block_cipher_with_cfb64_mode!(Aria128Cfb64, Aria128);
impl_block_cipher_with_cfb64_mode!(Aria192Cfb64, Aria192);
impl_block_cipher_with_cfb64_mode!(Aria256Cfb64, Aria256);

impl_block_cipher_with_cfb128_mode!(Sm4Cfb128, Sm4);
impl_block_cipher_with_cfb128_mode!(Aes128Cfb128, Aes128);
impl_block_cipher_with_cfb128_mode!(Aes192Cfb128, Aes192);
impl_block_cipher_with_cfb128_mode!(Aes256Cfb128, Aes256);
impl_block_cipher_with_cfb128_mode!(Camellia128Cfb128, Camellia128);
impl_block_cipher_with_cfb128_mode!(Camellia192Cfb128, Camellia192);
impl_block_cipher_with_cfb128_mode!(Camellia256Cfb128, Camellia256);
impl_block_cipher_with_cfb128_mode!(Aria128Cfb128, Aria128);
impl_block_cipher_with_cfb128_mode!(Aria192Cfb128, Aria192);
impl_block_cipher_with_cfb128_mode!(Aria256Cfb128, Aria256);


            
        
                                                   
                                                                        
                                                                        
                                             
                              

                                         
    
                                             
               
                                                                             
                                                   
                  
      
 

       
                       
                                                                         
                                                                         
                                  
                                 
                  
                                           
                              

                                       
                                           
                                               

                                       
                                           
                                              

                                               
 

       
                        
                                                                         
                                                                         
                                  
                                 
                            
                                            
                              

                                        
                                           
                                         

                                        
                                           
                                        

                                               
 

       
                           
                                            
                                                                                    
                                                                         
                                                                         
                                           
                              

                                       
                      
                      
                                 
                                           
                                               
                                                 
 

       
                           
                                            
                                                                                    
                                                                         
                                                                         
                                           
                              

                                       

                                  
                                           
                                              
                                                
 

       
                           
                                            
                                                                                    
                                                                         
                                                                         
                                           
                              

                                       

                                                   
                                           
                                               
                                  
                                     
       
 

       
                           
                                            
                                                                                    
                                                                         
                                                                         
                                           
                              

                                       

                                                    
                                           
                                              
                                 
                                    
       
 

       
                             
                                               
                                                                                    
                                                                         
                                                                         
                                             
                              

                                         

                                  
                                 
                                 
                                 
       
            

                                           
                                               
                                               
                                 
                                 
                                 
       
                  
 

       
                             
                                               
                                                                                    
                                                                         
                                                                         
                                             
                              

                                         

                                   
                                 
                                 
                                 
       
            

                                           
                                              
                                              
                                 
                                 
                                 
       
                  
 