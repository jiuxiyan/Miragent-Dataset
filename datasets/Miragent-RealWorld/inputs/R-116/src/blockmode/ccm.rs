                             
                                      
   
                                                                                                          
                                                                                
   
      
                                                                   
   
          
                                                    
use crate::mem::constant_time_eq;
use crate::util::xor_si128_inplace;
use crate::blockcipher::{
    Sm4,
    Aes128, Aes256, 
    Camellia128, Camellia256,
    Aria128, Aria256,
};


macro_rules! impl_block_cipher_with_ccm_mode {
    ($name:tt, $cipher:tt, $nlen:tt, $tlen:tt, $q:tt) => {
        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
        }

                                                  
                                                        
        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const NONCE_LEN: usize = $nlen;
            pub const TAG_LEN: usize   = $tlen;
            
            #[cfg(target_pointer_width = "64")]
            pub const A_MAX: usize = usize::MAX;                             
            #[cfg(target_pointer_width = "32")]
            pub const A_MAX: usize = usize::MAX;                             
            
            pub const P_MAX: usize = 16777215;                               
            pub const C_MAX: usize = Self::P_MAX + Self::TAG_LEN;             
            
            pub const N_MIN: usize = Self::NONCE_LEN;
            pub const N_MAX: usize = Self::NONCE_LEN;

                          
            pub const Q: u8 = $q;
                                                    
                                                                   
            pub const M: u8 = (Self::TAG_LEN as u8 - 2) / 2;           
                                            
                                                                                                          
                                                                    
                                           
                             
            pub const L: u8 = Self::Q - 1;


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);

                let cipher = $cipher::new(key);
                
                Self { cipher, }
            }
            
                      
            #[inline]
            fn cbc_mac(&self, nonce: &[u8], aad: &[u8], m: &[u8]) -> [u8; Self::BLOCK_LEN] {
                let alen = aad.len();
                let mlen = m.len();

                let mut b0  = [0u8; Self::BLOCK_LEN];
                                          
                                           
                                       
                                         
                                      
                   
                                                                                       
                   
                                        
                                                      
                                                      
                                     
                                  
                                  
                   
                                                                                                       
                                                                                    
                   
                let adata_bit = if alen == 0 { 0b_0000_0000 } else { 0b_0100_0000 };
                let m_bit = Self::M << 3;         
                let l_bit = Self::L;
                
                b0[0] = adata_bit | m_bit | l_bit;                          
                b0[1..Self::NONCE_LEN + 1].copy_from_slice(nonce);            

                let n = Self::BLOCK_LEN - (Self::NONCE_LEN + 1);
                let mlen_octets = mlen.to_be_bytes();
                let offset = mlen_octets.len() - n;
                b0[Self::NONCE_LEN + 1..].copy_from_slice(&mlen_octets[offset..]);        

                           
                let mut tag = b0;
                self.cipher.encrypt(&mut tag);

                let mut block = [0u8; Self::BLOCK_LEN];
                
                                  
                if alen > 0 {
                    let mut n = 0usize;
                    if alen < 65280 {
                                                  
                        n = 2;
                        block[0..2].copy_from_slice(&(alen as u16).to_be_bytes());
                    } else if alen <= core::u32::MAX as usize {
                                                      
                        n = 6;
                        block[0] = 0xFF;
                        block[1] = 0xFE;
                        block[2..6].copy_from_slice(&(alen as u32).to_be_bytes());
                    } else {
                                              
                        if cfg!(target_pointer_width = "64") {
                            n = 10;
                            block[0] = 0xFF;
                            block[1] = 0xFF;
                            block[2..10].copy_from_slice(&(alen as u64).to_be_bytes());
                        } else {
                            unreachable!()
                        }
                    }

                    let r = block.len() - n;
                    if r >= alen {
                        block[n..n + alen].copy_from_slice(aad);

                        xor_si128_inplace(&mut tag, &block);

                        self.cipher.encrypt(&mut tag);
                    } else {
                        block[n..].copy_from_slice(&aad[..Self::BLOCK_LEN - n]);

                        xor_si128_inplace(&mut tag, &block);
                        self.cipher.encrypt(&mut tag);

                        let aad = &aad[r..];
                        let n = aad.len() / Self::BLOCK_LEN;
                        for i in 0..n {
                            let chunk = &aad[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                            xor_si128_inplace(&mut tag, chunk);
                            self.cipher.encrypt(&mut tag);
                        }

                        if aad.len() % Self::BLOCK_LEN != 0 {
                            let rem = &aad[n * Self::BLOCK_LEN..];
                            let rlen = rem.len();

                            let mut last_block = [0u8; Self::BLOCK_LEN];
                            last_block[..rlen].copy_from_slice(rem);
                            
                            xor_si128_inplace(&mut tag, &last_block);
                            self.cipher.encrypt(&mut tag);
                        }
                    }
                }

                          
                let mlen = m.len();
                let n = mlen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &m[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    xor_si128_inplace(&mut tag, chunk);
                    self.cipher.encrypt(&mut tag);
                }

                if mlen % Self::BLOCK_LEN != 0 {
                    let rem = &m[n * Self::BLOCK_LEN..];
                    let rlen = rem.len();

                    let mut last_block = [0u8; Self::BLOCK_LEN];
                    last_block[..rlen].copy_from_slice(rem);

                    xor_si128_inplace(&mut tag, &last_block);
                    self.cipher.encrypt(&mut tag);
                }

                tag
            }

                                                      
            #[cfg(any(target_pointer_width = "32", target_pointer_width = "64"))]
            #[inline]
            fn ctr(nonce: &[u8], block: &mut [u8; Self::BLOCK_LEN], block_idx: usize) {
                block[0] = Self::L;                                                        
                block[1..Self::NONCE_LEN + 1].copy_from_slice(nonce);                  
                
                            
                let b = &mut block[Self::NONCE_LEN + 1..];
                let block_idx_octets = block_idx.to_be_bytes();
                                           
                let block_idx_octets_len = core::mem::size_of::<usize>();
                
                let offset = block_idx_octets_len - b.len();
                b.copy_from_slice(&block_idx_octets[offset..]);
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
                let (ciphertext_and_plaintext, tag_in) = aead_pkt.split_at_mut(clen);

                self.decrypt_slice_detached(nonce, aad, ciphertext_and_plaintext, &tag_in)
            }

            pub fn encrypt_slice_detached(&self, nonce: &[u8], aad: &[u8], plaintext_in_ciphertext_out: &mut [u8], tag_out: &mut [u8]) {
                assert_eq!(nonce.len(), Self::NONCE_LEN);

                let alen = aad.len();
                let plen = plaintext_in_ciphertext_out.len();
                let tlen = tag_out.len();

                debug_assert!(alen <= Self::A_MAX);
                debug_assert!(plen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                let mut tag = self.cbc_mac(nonce, aad, &plaintext_in_ciphertext_out);

                let mut counter_block = [0u8; Self::BLOCK_LEN];

                Self::ctr(nonce, &mut counter_block, 0);
                self.cipher.encrypt(&mut counter_block);
                xor_si128_inplace(&mut tag, &counter_block);

                let n = plen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &mut plaintext_in_ciphertext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];

                    Self::ctr(nonce, &mut counter_block, i + 1);
                    self.cipher.encrypt(&mut counter_block);

                    xor_si128_inplace(chunk, &counter_block);
                }

                if plen % Self::BLOCK_LEN != 0 {
                    let rem = &mut plaintext_in_ciphertext_out[n * Self::BLOCK_LEN..];
                    let rlen = rem.len();

                    Self::ctr(nonce, &mut counter_block, n + 1);
                    self.cipher.encrypt(&mut counter_block);

                    for i in 0..rlen {
                        rem[i] ^= counter_block[i];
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

                let mut counter_block = [0u8; Self::BLOCK_LEN];

                Self::ctr(nonce, &mut counter_block, 0);
                self.cipher.encrypt(&mut counter_block);

                let b0 = counter_block.clone();

                let n = clen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &mut ciphertext_in_plaintext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];

                    Self::ctr(nonce, &mut counter_block, i + 1);
                    self.cipher.encrypt(&mut counter_block);

                    xor_si128_inplace(chunk, &counter_block);
                }

                if clen % Self::BLOCK_LEN != 0 {
                    let rem = &mut ciphertext_in_plaintext_out[n * Self::BLOCK_LEN..];
                    let rlen = rem.len();

                    Self::ctr(nonce, &mut counter_block, n + 1);
                    self.cipher.encrypt(&mut counter_block);

                    for i in 0..rlen {
                        rem[i] ^= counter_block[i];
                    }
                }

                let mut tag = self.cbc_mac(nonce, aad, &ciphertext_in_plaintext_out);
                xor_si128_inplace(&mut tag, &b0);

                         
                constant_time_eq(tag_in, &tag[..Self::TAG_LEN])
            }
        }

    }
}


                                                                                   
                                                                       
                                                            
            
                                                                                                                
            
                                                                                                                

                                                     
impl_block_cipher_with_ccm_mode!(Aes128Ccm, Aes128, 12, 16, 3);                                        
                                                     
impl_block_cipher_with_ccm_mode!(Aes128CcmShort, Aes128, 11, 16, 3);                                   
                                                     
impl_block_cipher_with_ccm_mode!(Aes128CcmShort8, Aes128, 11, 8, 3);                                   
                                                     
impl_block_cipher_with_ccm_mode!(Aes128CcmShort12, Aes128, 11, 12, 3);                                 
                                                     
impl_block_cipher_with_ccm_mode!(Aes128Ccm8, Aes128, 12, 8, 3);                                        


                                                     
impl_block_cipher_with_ccm_mode!(Aes256Ccm, Aes256, 12, 16, 3);                                        
                                                     
impl_block_cipher_with_ccm_mode!(Aes256CcmShort, Aes256, 11, 16, 3);                                   
                                                     
impl_block_cipher_with_ccm_mode!(Aes256CcmShort8, Aes256, 11, 8, 3);                                   
                                                     
impl_block_cipher_with_ccm_mode!(Aes256CcmShort12, Aes256, 11, 12, 3);                                 
                                                     
impl_block_cipher_with_ccm_mode!(Aes256Ccm8, Aes256, 12, 8, 3);                                        


impl_block_cipher_with_ccm_mode!(Sm4Ccm, Sm4, 12, 16, 3);                                                 
impl_block_cipher_with_ccm_mode!(Camellia128Ccm, Camellia128, 12, 16, 3);                                 
impl_block_cipher_with_ccm_mode!(Aria128Ccm, Aria128, 12, 16, 3);                                         
impl_block_cipher_with_ccm_mode!(Camellia256Ccm, Camellia256, 12, 16, 3);                                 
impl_block_cipher_with_ccm_mode!(Aria256Ccm, Aria256, 12, 16, 3);                                         


            
                                               
                                                                            
                            
 

       
                                           
                                                                                     
                                                                            
                                                          
                                                        
                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                 

                                                                
                                                            
 

       
                                       
                       
                                                    

                       
                                                                                     
                                                                            
                                                          
                                                        
                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                 

                       
                                                                                     
                                                                            
                                                           
                                                        
                                                         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                    

                       
                                                                                     
                                                                            
                                                           
                                                        
                                                      
         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                        

                       
                                                                                     
                                                                            
                                                                        
                                           
                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                 

                       
                                                                                     
                                                                            
                                                                        
                                                                                                  
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                    

                       
                                                                                     
                                                                            
                                                                        
                                                                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                        

    
                        
                                                                                     
                                                                            
                                                           
                                                        
                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                 

                        
                                                                                     
                                                                            
                                                           
                                                        
                                                         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                    

                        
                                                                                     
                                                                            
                                                           
                                                        
                                                      
         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                             
                                                      
                                        

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                 

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                    

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
         
                               
                                                   
                                                                         
                                                   
                                                                
                                                                
                                                      
                                        

 

       
                                        
                       
                                                                                     
                                                                            
                                                           
                                                        
                                                      
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                        

                       
                                                                                     
                                                                            
                                                           
                                                        
                                                         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                           

                       
                                                                                     
                                                                            
                                                           
                                                        
                                                      
         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                              

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                        

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                           

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                              


                        
                                                                                     
                                                                            
                                                           
                                                        
                                                      
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                        

                        
                                                                                     
                                                                            
                                                           
                                                        
                                                         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                           

                        
                                                                                     
                                                                            
                                                           
                                                        
                                                      
         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                             
                                                      
                                              

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                        

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                           

                        
                                                                                     
                                                                            
                                                                        
                                           
                                                      
         
                               
                                                   
                                                                          
                                                    
                                                                
                                                                
                                                      
                                              
 
