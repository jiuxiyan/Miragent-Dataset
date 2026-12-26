                                              
                                                                                
   
        
                                                                          
                                                                                               
   
use crate::blockcipher::{
    Rc2FixedSize, Sm4,
    Aes128, Aes192, Aes256,
    Camellia128, Camellia192, Camellia256,
};


macro_rules! impl_block_cipher_with_ecb_mode {
    ($name:tt, $cipher:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            
            
            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);

                let cipher = $cipher::new(key);

                Self { cipher }
            }
            
                                                                                     
                                                                                      
                                               
            pub fn encrypt(&mut self, blocks: &mut [u8]) {
                assert_eq!(blocks.len() % Self::BLOCK_LEN, 0);

                for plaintext in blocks.chunks_mut(Self::BLOCK_LEN) {
                    debug_assert_eq!(plaintext.len(), Self::BLOCK_LEN);

                    self.cipher.encrypt(plaintext);
                }
            }

                                                                                     
                                                                                      
                                               
            pub fn decrypt(&mut self, blocks: &mut [u8]) {
                assert_eq!(blocks.len() % Self::BLOCK_LEN, 0);

                for ciphertext in blocks.chunks_mut(Self::BLOCK_LEN) {
                    debug_assert_eq!(ciphertext.len(), Self::BLOCK_LEN);

                    self.cipher.decrypt(ciphertext);
                }
            }
        }
    };
}

impl_block_cipher_with_ecb_mode!(Aes128Ecb, Aes128);
impl_block_cipher_with_ecb_mode!(Aes192Ecb, Aes192);
impl_block_cipher_with_ecb_mode!(Aes256Ecb, Aes256);

impl_block_cipher_with_ecb_mode!(Camellia128Ecb, Camellia128);
impl_block_cipher_with_ecb_mode!(Camellia192Ecb, Camellia192);
impl_block_cipher_with_ecb_mode!(Camellia256Ecb, Camellia256);

impl_block_cipher_with_ecb_mode!(Rc2FixedSizeEcb, Rc2FixedSize);

impl_block_cipher_with_ecb_mode!(Sm4Ecb, Sm4);


       
                          
                                           
                                                                                    
                                                                         

                                          

                                  
                                 
                                 
                                 
                                            

                                           
                                    

                                               
                                 
                                 
                                 
                                                 
 

       
                          
                                           
                                                                                    
                                                                         

                                          

                                   
                                 
                                 
                                 
                                            

                                           
                                   

                                              
                                 
                                 
                                 
                                                 
 