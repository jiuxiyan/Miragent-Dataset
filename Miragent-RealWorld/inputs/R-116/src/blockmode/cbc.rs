                                  
   
                                                                                                         
                                                                                                         
                                                                             


                                                
                                                                                
   
        
                                                                          
                                                                                               
   
use crate::blockcipher::{
    Rc2FixedSize, Sm4,
    Aes128, Aes192, Aes256,
    Camellia128, Camellia192, Camellia256,
    Aria128, Aria192, Aria256,
};


macro_rules! impl_block_cipher_with_cbc_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }
        
        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const IV_LEN: usize    = $cipher::BLOCK_LEN;
            

            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                
                let cipher = $cipher::new(key);

                Self { cipher }
            }
            
                                                                                     
                                                                                      
                                               
            pub fn encrypt(&mut self, iv: &[u8; Self::IV_LEN], blocks: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);
                assert_eq!(blocks.len() % Self::BLOCK_LEN, 0);

                let mut last_block = iv.clone();
                for plaintext in blocks.chunks_mut(Self::BLOCK_LEN) {
                    debug_assert_eq!(plaintext.len(), Self::BLOCK_LEN);

                    for i in 0..Self::BLOCK_LEN {
                        plaintext[i] ^= last_block[i];
                    }

                    self.cipher.encrypt(plaintext);

                    for i in 0..Self::BLOCK_LEN {
                        last_block[i] = plaintext[i];
                    }
                }
            }

                                                                                     
                                                                                      
                                               
            pub fn decrypt(&mut self, iv: &[u8; Self::IV_LEN], blocks: &mut [u8]) {
                debug_assert_eq!(iv.len(), Self::IV_LEN);
                assert_eq!(blocks.len() % Self::BLOCK_LEN, 0);

                let mut last_block = iv.clone();
                for ciphertext in blocks.chunks_mut(Self::BLOCK_LEN) {
                    debug_assert_eq!(ciphertext.len(), Self::BLOCK_LEN);

                    let mut output_block = [0u8; Self::BLOCK_LEN];
                    for i in 0..Self::BLOCK_LEN {
                        output_block[i] = ciphertext[i];
                    }

                    self.cipher.decrypt(&mut output_block);
                    
                    for i in 0..Self::BLOCK_LEN {
                        output_block[i] ^= last_block[i];
                        last_block[i] = ciphertext[i];
                        ciphertext[i] = output_block[i];
                    }
                }
            }
        }
    }
}


impl_block_cipher_with_cbc_mode!(Rc2FixedSizeCbc, Rc2FixedSize);
impl_block_cipher_with_cbc_mode!(Sm4Cbc, Sm4);
impl_block_cipher_with_cbc_mode!(Aria128Cbc, Aria128);
impl_block_cipher_with_cbc_mode!(Aria192Cbc, Aria192);
impl_block_cipher_with_cbc_mode!(Aria256Cbc, Aria256);
impl_block_cipher_with_cbc_mode!(Aes128Cbc, Aes128);
impl_block_cipher_with_cbc_mode!(Aes192Cbc, Aes192);
impl_block_cipher_with_cbc_mode!(Aes256Cbc, Aes256);
impl_block_cipher_with_cbc_mode!(Camellia128Cbc, Camellia128);
impl_block_cipher_with_cbc_mode!(Camellia192Cbc, Camellia192);
impl_block_cipher_with_cbc_mode!(Camellia256Cbc, Camellia256);


            
        
                                                
                                                                       
                                                                        
                                          
                              

                                          
    
                                          
               
                                                                          
                                             
                  
      
 

       
                          
                                           
                                                                                    
                                                                         
                                                                        
                                          
                              

                                          

                                  
                                 
                                 
                                 
                                            

                                           
                                         

                                               
                                 
                                 
                                 
                                                 
 

       
                          
                                           
                                                                                    
                                                                         
                                                                        
                                          
                              

                                          

                                   
                                 
                                 
                                 
                                            

                                           
                                        

                                              
                                 
                                 
                                 
                                                 
 