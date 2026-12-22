                                          
                                                                                
use crate::blockcipher::{
    Rc2FixedSize, Sm4,
    Aes128, Aes192, Aes256,
    Camellia128, Camellia192, Camellia256,
    Aria128, Aria192, Aria256,
};


macro_rules! impl_block_cipher_with_ofb_mode {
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

            
            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);

                let cipher = $cipher::new(key);
                
                Self { cipher }
            }
            
            pub fn encrypt_slice(&self, iv: &[u8; Self::IV_LEN], plaintext_in_ciphertext_out: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                let mut last_input_block = iv.clone();
                for plaintext in plaintext_in_ciphertext_out.chunks_mut(Self::BLOCK_LEN) {

                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);

                    for i in 0..plaintext.len() {
                        plaintext[i] ^= output_block[i];
                    }

                    last_input_block = output_block;
                }
            }

            pub fn decrypt_slice(&self, iv: &[u8; Self::IV_LEN], ciphertext_in_plaintext_out: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);

                let mut last_input_block = iv.clone();
                for ciphertext in ciphertext_in_plaintext_out.chunks_mut(Self::BLOCK_LEN) {

                    let mut output_block = last_input_block.clone();
                    self.cipher.encrypt(&mut output_block);
                    
                    for i in 0..ciphertext.len() {
                        ciphertext[i] ^= output_block[i];
                    }

                    last_input_block = output_block;
                }
            }
        }
    }
}


impl_block_cipher_with_ofb_mode!(Sm4Ofb, Sm4);
impl_block_cipher_with_ofb_mode!(Rc2FixedSizeOfb, Rc2FixedSize);
impl_block_cipher_with_ofb_mode!(Aes128Ofb, Aes128);
impl_block_cipher_with_ofb_mode!(Aes192Ofb, Aes192);
impl_block_cipher_with_ofb_mode!(Aes256Ofb, Aes256);
impl_block_cipher_with_ofb_mode!(Camellia128Ofb, Camellia128);
impl_block_cipher_with_ofb_mode!(Camellia192Ofb, Camellia192);
impl_block_cipher_with_ofb_mode!(Camellia256Ofb, Camellia256);
impl_block_cipher_with_ofb_mode!(Aria128Ofb, Aria128);
impl_block_cipher_with_ofb_mode!(Aria192Ofb, Aria192);
impl_block_cipher_with_ofb_mode!(Aria256Ofb, Aria256);


            
        
                                                
                                                                       
                                                                        
                                          
                              

                                      
    
                                          
               
                                                                          
                                                   
                  
      
 

       
                      
                                                                         
                                                                         
                                  
                                 
                  
                                          
                              

                                      
                                           
                                               

                                      
                                           
                                              

                                               
 

       
                          
                                           
                                                                                    
                                                                         
                                                                         
                                          
                              

                                      

                                  
                                 
                                 
                                 
                                            

                                           
                                               

                                               
                                 
                                 
                                 
                                                 
 

       
                          
                                           
                                                                                    
                                                                         
                                                                         
                                          
                              

                                      

                                   
                                 
                                 
                                 
                                            

                                           
                                              

                                              
                                 
                                 
                                 
                                                 
 