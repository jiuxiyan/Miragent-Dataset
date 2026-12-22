                                                                                          
                                                                                
   
                       
                                                    
use crate::mem::constant_time_eq;
use crate::util::xor_si128_inplace;
use crate::mac::GHash;
use crate::blockcipher::{
    Sm4,
    Aes128, Aes256, 
    Camellia128, Camellia256,
    Aria128, Aria256,
};


         
                                                                                                                      
                                                                                   
                                                       
   

const GCM_BLOCK_LEN: usize = 16;


macro_rules! impl_block_cipher_with_gcm_mode {
    ($name:tt, $cipher:tt, $tlen:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
            ghash: GHash,
        }

                                                  
                                                        
        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
                                                                                                                                
                                                                                                            
            pub const NONCE_LEN: usize = 12;
            pub const TAG_LEN: usize   = $tlen;
            
            #[cfg(target_pointer_width = "64")]
            pub const A_MAX: usize = 2305843009213693951;            
            #[cfg(target_pointer_width = "32")]
            pub const A_MAX: usize = usize::MAX;                     

            #[cfg(target_pointer_width = "64")]
            pub const P_MAX: usize = 68719476735;                            
            #[cfg(target_pointer_width = "32")]
            pub const P_MAX: usize = usize::MAX - Self::TAG_LEN;             
            
            #[cfg(target_pointer_width = "64")]
            pub const C_MAX: usize = 68719476721;                     
            #[cfg(target_pointer_width = "32")]
            pub const C_MAX: usize = usize::MAX;                      

            pub const N_MIN: usize = Self::NONCE_LEN;
            pub const N_MAX: usize = Self::NONCE_LEN;


            pub fn new(key: &[u8]) -> Self {
                                                                                                 
                assert_eq!(Self::BLOCK_LEN, GCM_BLOCK_LEN);
                assert_eq!(Self::BLOCK_LEN, GHash::BLOCK_LEN);
                assert_eq!(key.len(), Self::KEY_LEN);
                
                let cipher = $cipher::new(key);

                                                     
                let mut h = [0u8; Self::BLOCK_LEN];
                cipher.encrypt(&mut h);

                let ghash = GHash::new(&h);

                Self { cipher, ghash }
            }

            #[inline]
            fn ctr32(counter_block: &mut [u8; Self::BLOCK_LEN]) {
                let counter = u32::from_be_bytes([
                    counter_block[12], counter_block[13], counter_block[14], counter_block[15],
                ]);

                counter_block[Self::NONCE_LEN..Self::BLOCK_LEN].copy_from_slice(&counter.wrapping_add(1).to_be_bytes());
            }

            pub fn encrypt_slice(&self, nonce: &[u8], aad: &[u8], aead_pkt: &mut [u8]) {
                debug_assert!(aead_pkt.len() >= Self::TAG_LEN);

                let plen = aead_pkt.len() - Self::TAG_LEN;
                let (plaintext_in_ciphertext_out, tag_out) = aead_pkt.split_at_mut(plen);

                self.encrypt_slice_detached(nonce, aad, plaintext_in_ciphertext_out, tag_out)
            }

            pub fn decrypt_slice(&self, nonce: &[u8], aad: &[u8], aead_pkt: &mut [u8]) -> bool {
                debug_assert!(aead_pkt.len() >= Self::TAG_LEN);

                let clen = aead_pkt.len() - Self::TAG_LEN;
                let (ciphertext_in_plaintext_out, tag_in) = aead_pkt.split_at_mut(clen);

                self.decrypt_slice_detached(nonce, aad, ciphertext_in_plaintext_out, &tag_in)
            }

            pub fn encrypt_slice_detached(&self, nonce: &[u8], aad: &[u8], plaintext_in_ciphertext_out: &mut [u8], tag_out: &mut [u8]) {
                                                                                    
                assert_eq!(nonce.len(), Self::NONCE_LEN);

                let alen = aad.len();
                let plen = plaintext_in_ciphertext_out.len();
                let tlen = tag_out.len();

                debug_assert!(alen <= Self::A_MAX);
                debug_assert!(plen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                let mut mac = self.ghash.clone();

                let mut counter_block = [0u8; Self::BLOCK_LEN];
                counter_block[..Self::NONCE_LEN].copy_from_slice(&nonce[..Self::NONCE_LEN]);
                counter_block[15] = 1;                                      

                let mut base_ectr = counter_block.clone();
                self.cipher.encrypt(&mut base_ectr);

                mac.update(aad);

                                        
                let n = plen / Self::BLOCK_LEN;
                for i in 0..n {
                    Self::ctr32(&mut counter_block);
                    
                    let mut ectr = counter_block.clone();
                    self.cipher.encrypt(&mut ectr);

                    let block = &mut plaintext_in_ciphertext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    
                    xor_si128_inplace(block, &ectr);

                    mac.update(&block);
                }

                if plen % Self::BLOCK_LEN != 0 {
                    Self::ctr32(&mut counter_block);
                    
                    let mut ectr = counter_block.clone();
                    self.cipher.encrypt(&mut ectr);

                    let rem = &mut plaintext_in_ciphertext_out[n * Self::BLOCK_LEN..];
                    for i in 0..rem.len() {
                        rem[i] ^= ectr[i];
                    }

                    mac.update(&rem);
                }

                           
                let mut octets = [0u8; Self::BLOCK_LEN];
                octets[0.. 8].copy_from_slice(&((alen as u64) * 8).to_be_bytes());
                octets[8..16].copy_from_slice(&((plen as u64) * 8).to_be_bytes());

                mac.update(&octets);

                let mut tag = [0u8; Self::TAG_LEN];
                tag[..Self::TAG_LEN].copy_from_slice(&base_ectr[..Self::TAG_LEN]);

                let code = mac.finalize();
                if Self::TAG_LEN == 16 {
                    xor_si128_inplace(&mut tag, &code);
                } else {
                    for i in 0..Self::TAG_LEN {
                        tag[i] ^= code[i];
                    }
                }

                tag_out.copy_from_slice(&tag[..Self::TAG_LEN]);
            }

            pub fn decrypt_slice_detached(&self, nonce: &[u8], aad: &[u8], ciphertext_in_plaintext_out: &mut [u8], tag_in: &[u8]) -> bool {
                                                                                    
                assert_eq!(nonce.len(), Self::NONCE_LEN);

                let alen = aad.len();
                let clen = ciphertext_in_plaintext_out.len();
                let tlen = tag_in.len();

                debug_assert!(alen <= Self::A_MAX);
                debug_assert!(clen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                let mut mac = self.ghash.clone();

                let mut counter_block = [0u8; Self::BLOCK_LEN];
                counter_block[..Self::NONCE_LEN].copy_from_slice(&nonce[..Self::NONCE_LEN]);
                counter_block[15] = 1;                                      
                
                let mut base_ectr = counter_block.clone();
                self.cipher.encrypt(&mut base_ectr);

                mac.update(&aad);

                                                   
                let n = clen / Self::BLOCK_LEN;
                for i in 0..n {
                    Self::ctr32(&mut counter_block);
                    
                    let mut ectr = counter_block.clone();
                    self.cipher.encrypt(&mut ectr);

                    let block = &mut ciphertext_in_plaintext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    
                    mac.update(&block);

                    xor_si128_inplace(block, &ectr);
                }

                if clen % Self::BLOCK_LEN != 0 {
                    Self::ctr32(&mut counter_block);
                    
                    let mut ectr = counter_block.clone();
                    self.cipher.encrypt(&mut ectr);

                    let rem = &mut ciphertext_in_plaintext_out[n * Self::BLOCK_LEN..];

                    mac.update(&rem);

                    for i in 0..rem.len() {
                        rem[i] ^= ectr[i];
                    }
                }
                
                           
                let mut octets = [0u8; 16];
                octets[0.. 8].copy_from_slice(&((alen as u64) * 8).to_be_bytes());
                octets[8..16].copy_from_slice(&((clen as u64) * 8).to_be_bytes());

                mac.update(&octets);

                let mut tag = [0u8; Self::TAG_LEN];
                tag[..Self::TAG_LEN].copy_from_slice(&base_ectr[..Self::TAG_LEN]);

                let code = mac.finalize();
                if Self::TAG_LEN == 16 {
                    xor_si128_inplace(&mut tag, &code);
                } else {
                    for i in 0..Self::TAG_LEN {
                        tag[i] ^= code[i];
                    }
                }

                         
                constant_time_eq(tag_in, &tag[..Self::TAG_LEN])
            }
        }
    }
}


impl_block_cipher_with_gcm_mode!(Aes128Gcm,   Aes128, 16);              
impl_block_cipher_with_gcm_mode!(Aes128Gcm8,  Aes128,  8);              
impl_block_cipher_with_gcm_mode!(Aes128Gcm12, Aes128, 12);              

impl_block_cipher_with_gcm_mode!(Aes256Gcm,   Aes256, 16);              
impl_block_cipher_with_gcm_mode!(Aes256Gcm8,  Aes256,  8);              
impl_block_cipher_with_gcm_mode!(Aes256Gcm12, Aes256, 12);              

impl_block_cipher_with_gcm_mode!(Sm4Gcm,         Sm4, 16);                      
impl_block_cipher_with_gcm_mode!(Camellia128Gcm, Camellia128, 16);              
impl_block_cipher_with_gcm_mode!(Aria128Gcm,     Aria128, 16);                  

impl_block_cipher_with_gcm_mode!(Camellia256Gcm, Camellia256, 16);              
impl_block_cipher_with_gcm_mode!(Aria256Gcm,     Aria256, 16);                  


       
                      
                                      
                                                                                           

                    
                                                                       
                                                              
                       
                                
                                                               

                                      
                                                             
                                                                                                       


                    
                                                                       
                                                              
                       
                                                                             
                               
                                                         
                                                                  

                                      
                                                                   

                                                                                                                 
                                                                                                                 


                    
                                                                       
                                                              
                       
                                                                  
                                 
                                 
                                            
                               
                                                         
                                                                  

                                      
                                                                   
                                                                                                 
                                 
                                 
                                                 
                                                                                                                 


                    
                                                                       
                                                              
                                                            
                    
                                                                  
                                 
                                 
                                    
                               
                                                         
                                                                  

                                      
                                                                   
                                                                                                 
                                 
                                 
                                         
                                                                                                                 
 