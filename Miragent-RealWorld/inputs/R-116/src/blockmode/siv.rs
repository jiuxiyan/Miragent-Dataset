                                   
                                                                                       
                                                                            
   
                         
                                      
   
                                                                                                              
                                      
   
                          
                                                                               
use super::dbl;
use crate::mem::constant_time_eq;
use crate::util::xor_si128_inplace;
use crate::util::and_si128_inplace;
use crate::blockcipher::{Aes128, Aes192, Aes256};


#[derive(Debug, PartialEq, Eq, Hash, Clone, Copy)]
pub struct AesSivCmacOpts {
    pub ignore_empty: bool,
}

impl Default for AesSivCmacOpts {
    fn default() -> Self {
        Self { ignore_empty: false }
    }
}

macro_rules! impl_block_cipher_with_siv_cmac_mode {
    ($name:tt, $cipher:tt) => {

        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
            cmac_cipher: $cipher,
            cmac_k1: [u8; Self::BLOCK_LEN],
            cmac_k2: [u8; Self::BLOCK_LEN],
        }
        
        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN * 2;                                        
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const TAG_LEN: usize   = 16;
            
            pub const A_MAX: usize = usize::MAX;                  
            pub const P_MAX: usize = usize::MAX - 16;         
            pub const C_MAX: usize = usize::MAX;                        
            
            pub const N_MIN: usize = 1;
            pub const N_MAX: usize = usize::MAX;

            pub const COMPONENTS_MAX: usize = 127;


            const BLOCK_ZERO: [u8; Self::BLOCK_LEN] = [0u8; Self::BLOCK_LEN];
                                                 
            const V1: [u8; Self::BLOCK_LEN] = [
                0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 
                0x7f, 0xff, 0xff, 0xff, 0x7f, 0xff, 0xff, 0xff, 
            ];


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);

                                  
                let k1 = &key[..$cipher::KEY_LEN];
                             
                let k2 = &key[$cipher::KEY_LEN..];

                let cipher = $cipher::new(k2);
                let cmac_cipher = $cipher::new(k1);
                
                                                    
                                                                  
                let mut cmac_k1 = [0u8; Self::BLOCK_LEN];
                cmac_cipher.encrypt(&mut cmac_k1);

                let cmac_k1 = dbl(u128::from_be_bytes(cmac_k1)).to_be_bytes();
                let cmac_k2 = dbl(u128::from_be_bytes(cmac_k1)).to_be_bytes();

                Self { cipher, cmac_cipher, cmac_k1, cmac_k2 }
            }

                                     
                                                  
            #[inline]
            fn cmac(&self, m: &[u8], last_block: Option<&[u8; Self::BLOCK_LEN]>) -> [u8; Self::BLOCK_LEN] {
                                                 
                                                                  
                if cfg!(debug_assertions) {
                    if last_block.is_some() {
                        assert!(m.len() > 0);
                    }
                }
                let mlen = if last_block.is_some() { m.len() + Self::BLOCK_LEN } else { m.len() };

                let mut padding_block = [
                    0x80, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
                ];
                
                if mlen < Self::BLOCK_LEN {
                    padding_block[..mlen].copy_from_slice(&m);
                    padding_block[mlen] = 0x80;

                    xor_si128_inplace(&mut padding_block, &self.cmac_k2);

                    self.cmac_cipher.encrypt(&mut padding_block);
                    return padding_block;
                }

                if mlen == Self::BLOCK_LEN {
                    let data = match last_block {
                        Some(data) => &data[..],
                        None => &m[..],
                    };

                    let mut block = self.cmac_k1.clone();
                    xor_si128_inplace(&mut block, data);

                    self.cmac_cipher.encrypt(&mut block);
                    return block;
                }

                              
                let n = mlen / Self::BLOCK_LEN;
                let r = mlen % Self::BLOCK_LEN;

                let mut x = [0u8; Self::BLOCK_LEN];

                match last_block {
                    Some(last_block) => {
                        let chunks = m.chunks_exact(Self::BLOCK_LEN);
                        let rem = chunks.remainder();
                        for chunk in chunks {
                                  
                            xor_si128_inplace(&mut x, chunk);
                            self.cmac_cipher.encrypt(&mut x);
                        }

                        let rlen = rem.len();
                        if rlen == 0 {
                                     
                            xor_si128_inplace(&mut x, last_block);
                            xor_si128_inplace(&mut x, &self.cmac_k1);
                        } else {
                            let mut block = [0u8; Self::BLOCK_LEN];
                            block[..rlen].copy_from_slice(rem);
                            block[rlen..Self::BLOCK_LEN].copy_from_slice(&last_block[..Self::BLOCK_LEN - rlen]);

                                  
                            xor_si128_inplace(&mut x, &block);
                            self.cmac_cipher.encrypt(&mut x);

                                     
                            let mut block = [0u8; Self::BLOCK_LEN];
                            let rem = &last_block[Self::BLOCK_LEN - rlen..];
                            let rlen = rem.len();
                            block[..rlen].copy_from_slice(rem);
                            block[rlen] = 0x80;

                            xor_si128_inplace(&mut x, &block);
                            xor_si128_inplace(&mut x, &self.cmac_k2);
                        }
                    },
                    None => {
                        let mn = if r == 0 { n - 1 } else { n };
                        for i in 0..mn {
                                  
                            let start = i * Self::BLOCK_LEN;
                            let end   = start + Self::BLOCK_LEN;
                            let block = &m[start..end];

                            debug_assert_eq!(block.len(), Self::BLOCK_LEN);

                            xor_si128_inplace(&mut x, &block);

                            self.cmac_cipher.encrypt(&mut x);
                        }

                        let last_block_offset = mn * Self::BLOCK_LEN;
                        let last_block = &m[last_block_offset..];
                        let last_block_len = last_block.len();

                        if last_block_len == Self::BLOCK_LEN {
                            let block = last_block;

                            xor_si128_inplace(&mut x, &block);
                            xor_si128_inplace(&mut x, &self.cmac_k1);
                        } else {
                            let mut block = padding_block;
                            block[..last_block_len].copy_from_slice(&last_block);
                            block[last_block_len] = 0x80;

                            xor_si128_inplace(&mut x, &block);
                            xor_si128_inplace(&mut x, &self.cmac_k2);
                        }
                    }
                }

                self.cmac_cipher.encrypt(&mut x);

                return x;
            }

            #[inline]
            fn s2v(&self, components: &[&[u8]], payload: &[u8], opts: &AesSivCmacOpts) -> [u8; Self::BLOCK_LEN] {
                            
                                                                  
                if components.is_empty() && payload.is_empty() && !opts.ignore_empty {
                                                                                   
                                                            
                    let one = 1u128.to_be_bytes();
                    return self.cmac(&one, None);
                }

                let mut d = self.cmac(&Self::BLOCK_ZERO, None);
                for aad in components.iter() {
                    d = dbl(u128::from_be_bytes(d)).to_be_bytes();
                    let d2 = self.cmac(aad, None);

                    xor_si128_inplace(&mut d, &d2);
                }

                let plen = payload.len();
                if plen < Self::BLOCK_LEN {
                                             
                    let mut t = dbl(u128::from_be_bytes(d)).to_be_bytes();

                    for i in 0..plen {
                        t[i] ^= payload[i];
                    }
                    t[plen] ^= 0b1000_0000;

                    return self.cmac(&t, None);
                } else if plen == Self::BLOCK_LEN {
                    let mut block = [0u8; Self::BLOCK_LEN];
                    block.copy_from_slice(payload);

                    xor_si128_inplace(&mut block, &d);
                    return self.cmac(&block, None);
                } else if plen > Self::BLOCK_LEN {
                    let n = plen - Self::BLOCK_LEN;
                    
                    let m1 = &payload[..n];
                    let mut m2 = [0u8; Self::BLOCK_LEN];
                    m2.copy_from_slice(&payload[n..]);

                    xor_si128_inplace(&mut m2, &d);
                    return self.cmac(&m1, Some(&m2));
                } else {
                    unreachable!()
                }
            }

                     
                                                          
               
                                                                    
                                                                      
               
                                                                               
                                                                                                    
                                                                                                                                        
               
                                                                                                              
            pub fn encrypt_slice(&self, components: &[&[u8]], aead_pkt: &mut [u8]) {
                self.encrypt_slice_opt(components, aead_pkt, &AesSivCmacOpts { ignore_empty: false })
            }
            
            pub fn encrypt_slice_opt(&self, components: &[&[u8]], aead_pkt: &mut [u8], opts: &AesSivCmacOpts) {
                debug_assert!(aead_pkt.len() >= Self::TAG_LEN);

                let (tag_out, plaintext_in_ciphertext_out) = aead_pkt.split_at_mut(Self::TAG_LEN);

                self.encrypt_slice_opt_detached(components, plaintext_in_ciphertext_out, tag_out, opts)
            }

            pub fn decrypt_slice(&self, components: &[&[u8]], aead_pkt: &mut [u8]) -> bool {
                self.decrypt_slice_opt(components, aead_pkt, &AesSivCmacOpts { ignore_empty: false })
            }

            pub fn decrypt_slice_opt(&self, components: &[&[u8]], aead_pkt: &mut [u8], opts: &AesSivCmacOpts) -> bool {
                debug_assert!(aead_pkt.len() >= Self::TAG_LEN);

                let (tag_in, ciphertext_in_plaintext_out) = aead_pkt.split_at_mut(Self::TAG_LEN);

                self.decrypt_slice_opt_detached(components, ciphertext_in_plaintext_out, &tag_in, opts)
            }

            pub fn encrypt_slice_detached(&self, components: &[&[u8]], plaintext_in_ciphertext_out: &mut [u8], tag_out: &mut [u8]) {
                self.encrypt_slice_opt_detached(components, plaintext_in_ciphertext_out, tag_out, &AesSivCmacOpts { ignore_empty: false })
            }

            pub fn decrypt_slice_detached(&self, components: &[&[u8]], ciphertext_in_plaintext_out: &mut [u8], tag_in: &[u8]) -> bool {
                self.decrypt_slice_opt_detached(components, ciphertext_in_plaintext_out, tag_in, &AesSivCmacOpts { ignore_empty: false })
            }

            pub fn encrypt_slice_opt_detached(&self, components: &[&[u8]], plaintext_in_ciphertext_out: &mut [u8], tag_out: &mut [u8], opts: &AesSivCmacOpts) {
                let plen = plaintext_in_ciphertext_out.len();
                let tlen = tag_out.len();

                debug_assert!(plen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                assert!(components.len() < Self::COMPONENTS_MAX);

                                                
                let v = self.s2v(components, &plaintext_in_ciphertext_out, opts);
                                                                    
                let mut q = v.clone();
                and_si128_inplace(&mut q, &Self::V1);

                              
                let mut counter = u128::from_be_bytes(q);

                let n = plen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &mut plaintext_in_ciphertext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];

                    let mut keystream_block = counter.to_be_bytes();
                    self.cipher.encrypt(&mut keystream_block);

                    xor_si128_inplace(chunk, &keystream_block);

                    counter = counter.wrapping_add(1);
                }

                if plen % Self::BLOCK_LEN != 0 {
                    let rem = &mut plaintext_in_ciphertext_out[n * Self::BLOCK_LEN..];
                    let rlen = rem.len();

                    let mut keystream_block = counter.to_be_bytes();
                    self.cipher.encrypt(&mut keystream_block);

                    for i in 0..rlen {
                        rem[i] ^= keystream_block[i];
                    }

                                                         
                }
                
                tag_out.copy_from_slice(&v[..Self::TAG_LEN]);
            }

            pub fn decrypt_slice_opt_detached(&self, components: &[&[u8]], ciphertext_in_plaintext_out: &mut [u8], tag_in: &[u8], opts: &AesSivCmacOpts) -> bool {
                let clen = ciphertext_in_plaintext_out.len();
                let tlen = tag_in.len();

                debug_assert!(clen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                assert!(components.len() < Self::COMPONENTS_MAX);

                let mut q = [0u8; Self::BLOCK_LEN];
                q[..Self::TAG_LEN].copy_from_slice(tag_in);
                and_si128_inplace(&mut q, &Self::V1);

                              
                let mut counter = u128::from_be_bytes(q);

                let n = clen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &mut ciphertext_in_plaintext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];

                    let mut keystream_block = counter.to_be_bytes();
                    self.cipher.encrypt(&mut keystream_block);

                    xor_si128_inplace(chunk, &keystream_block);

                    counter = counter.wrapping_add(1);
                }

                if clen % Self::BLOCK_LEN != 0 {
                    let rem = &mut ciphertext_in_plaintext_out[n * Self::BLOCK_LEN..];
                    let rlen = rem.len();

                    let mut keystream_block = counter.to_be_bytes();
                    self.cipher.encrypt(&mut keystream_block);

                    for i in 0..rlen {
                        rem[i] ^= keystream_block[i];
                    }

                                                         
                }

                                                
                let tag = self.s2v(components, &ciphertext_in_plaintext_out, opts);
                         
                constant_time_eq(tag_in, &tag[..Self::TAG_LEN])
            }
        }
    }
}

impl_block_cipher_with_siv_cmac_mode!(AesSivCmac256, Aes128);
impl_block_cipher_with_siv_cmac_mode!(AesSivCmac384, Aes192);
impl_block_cipher_with_siv_cmac_mode!(AesSivCmac512, Aes256);



       
                                          
                                                                                                  
                                                                                                       
                                
                                

                                          

                                                           
                                             

                                                   

                               
                                                                       
 

       
                                          
                                                                                                  
                                                                                                       
                                                               
                                
    
                                          
    
                                                           
                                             
    
                                                   
    
                               
                                                                       
 

       
                                       
                                                                                                  
                                                                                            
                                                                            
                                

                                          

                                                           
                                             

                                                                    
                                                                                
                                                     
                                                          
    
                               
                                                                       
 

       
                       
                                            
                                                            
                                            
    
                                          

                             
                             
                                                                                       
                                                                                       

                                     
                                    
                                                                                         

                                                                     
                                    
                                                                                         

                                                          
                                 
                            
                                    
                                                                                         

                          
                                 
                                 
                                 
                                            
                                    
                                                                                         
 

       
                               
                                                                  
                                            
                                                                  
                            
                                                                         
                                                                               
                                        

                                          
                                                                     
                          
                                                                              
 

       
                               
                                                           
                                                       
                                                                  
                                            
                                                                  
                            
                                                                         

                             
                                                   
                                        
                                        
     

                                          
                                                           
                                       
                                                       
                                             

    
                                                         
                                                       
                                                                  
                                            
                                  
                                 
                                 
                            
                                                                 
                                                                             
                                                                  
                                 
                                          
                             
                                                   
                                        
                                        
     
                                          
                                                                         
                                                                                       
                                 
                                 
                                               
 




                                             
