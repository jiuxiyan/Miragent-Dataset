                                             
                                      
   
                                                                               
                                                                                                                  
use super::dbl;
use crate::mem::constant_time_eq;
use crate::util::xor_si128_inplace;
use crate::blockcipher::{Aes128, Aes192, Aes256};


macro_rules! impl_block_cipher_with_ocb_mode {
    ($name:tt, $cipher:tt, $tlen:tt) => {

        #[derive(Clone)]
        pub struct $name {
            cipher: $cipher,
            table: [[u8; Self::BLOCK_LEN]; 32],
        }
        
        impl $name {
            pub const KEY_LEN: usize   = $cipher::KEY_LEN;
            pub const BLOCK_LEN: usize = $cipher::BLOCK_LEN;
            pub const TAG_LEN: usize   = $tlen;
            
                                                        
            pub const A_MAX: usize = usize::MAX;
            pub const P_MAX: usize = usize::MAX - Self::TAG_LEN;
            pub const C_MAX: usize = usize::MAX;

            pub const N_MIN: usize =  1;
            pub const N_MAX: usize = 15;

            const STRETCH_LEN: usize = Self::BLOCK_LEN + 8;


            pub fn new(key: &[u8]) -> Self {
                assert_eq!(key.len(), Self::KEY_LEN);
                assert_eq!(Self::BLOCK_LEN, 16);
                
                let cipher = $cipher::new(key);

                                                     
                let mut table = [[0u8; Self::BLOCK_LEN]; 32];
                let mut double = [0u8; Self::BLOCK_LEN];
                cipher.encrypt(&mut double);

                table[0] = double;
                for i in 1..32 {
                    double = dbl(u128::from_be_bytes(double)).to_be_bytes();
                    table[i] = double;
                }

                Self {
                    cipher,
                    table,
                }
            }

            #[inline]
            fn calc_offset_0(&self, nonce: &[u8]) -> [u8; Self::BLOCK_LEN] {
                assert!(nonce.len() >= Self::N_MIN && nonce.len() <= Self::N_MAX);

                let nlen = nonce.len();

                                                                                      
                let mut nonce_ = [0u8; Self::BLOCK_LEN];
                nonce_[16 - nlen..].copy_from_slice(&nonce);

                nonce_[0] = ((Self::TAG_LEN as u8 * 8) % 128) << 1;
                nonce_[16 - nlen - 1] |= 0x01;

                let bottom = (nonce_[15] & 0b0011_1111) as usize;

                                                                
                let mut ktop = nonce_.clone();
                ktop[15] &= 0b1100_0000;
                self.cipher.encrypt(&mut ktop);

                                                                  
                                                   
                let mut stretch = [0u8; Self::STRETCH_LEN];
                stretch[..Self::BLOCK_LEN].copy_from_slice(&ktop);

                unsafe {
                    let a = (&ktop[0..]).as_ptr() as *const u64;
                    let b = (&ktop[1..]).as_ptr() as *const u64;
                    let c = *a ^ *b;
                    stretch[Self::BLOCK_LEN..Self::STRETCH_LEN].copy_from_slice(&c.to_ne_bytes());
                }
                
                                                           
                let mut offset_0 = [0u8; Self::BLOCK_LEN];

                match bottom {
                    0 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[0..Self::BLOCK_LEN + 0]);
                    },
                    8 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[1..Self::BLOCK_LEN + 1]);
                    },
                    16 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[2..Self::BLOCK_LEN + 2]);
                    },
                    24 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[3..Self::BLOCK_LEN + 3]);
                    },
                    32 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[4..Self::BLOCK_LEN + 4]);
                    },
                    40 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[5..Self::BLOCK_LEN + 5]);
                    },
                    48 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[6..Self::BLOCK_LEN + 6]);
                    },
                    56 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[7..Self::BLOCK_LEN + 7]);
                    },
                    64 => {
                        offset_0[0..Self::BLOCK_LEN].copy_from_slice(&stretch[8..Self::BLOCK_LEN + 8]);
                    },
                    _ => {
                                    
                        let n_bytes = bottom / 8;
                        let n_bits  = bottom % 8;
                        assert!(n_bits > 0 );

                        let mut c = stretch[n_bytes] << n_bits;
                        let stretch_slice = &stretch[n_bytes + 1..];
                        for i in 0..Self::BLOCK_LEN {
                            let v = stretch_slice[i];
                            offset_0[i] = c | v >> ( 8 - n_bits );
                            c = v  << n_bits;
                        }
                    }
                }

                offset_0
            }

                                                     
                                                              
            #[inline]
            fn hash(&self, aad: &[u8]) -> [u8; Self::BLOCK_LEN] {
                let alen = aad.len();

                let mut sum = [0u8; Self::BLOCK_LEN];
                let mut offset = [0u8; Self::BLOCK_LEN];

                let n = alen / Self::BLOCK_LEN;
                for i in 0..n {
                    let chunk = &aad[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    let block_idx = i + 1;

                    let ntz = block_idx.trailing_zeros() as usize;
                    let double;
                    if ntz > 30 {
                        let mut tmp = self.table[31];
                        for _ in 30..ntz {
                            tmp = dbl(u128::from_be_bytes(tmp)).to_be_bytes();
                        }
                        double = tmp;
                    } else {
                        double = self.table[ntz + 2];
                    }

                    xor_si128_inplace(&mut offset, &double);

                    let mut block = offset.clone();
                    xor_si128_inplace(&mut block, chunk);

                    self.cipher.encrypt(&mut block);
                    xor_si128_inplace(&mut sum, &block);
                }

                if alen % Self::BLOCK_LEN > 0 {
                                 
                    let remainder = &aad[n * Self::BLOCK_LEN..];

                    let double_z1 = self.table[0];
                    xor_si128_inplace(&mut offset, &double_z1);

                    let mut block = [0u8; Self::BLOCK_LEN];
                    block[..remainder.len()].copy_from_slice(remainder);
                    block[remainder.len()] = 0x80;

                    xor_si128_inplace(&mut block, &offset);

                    self.cipher.encrypt(&mut block);

                    xor_si128_inplace(&mut sum, &block);
                } else {
                                                                                

                }

                sum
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
                let alen = aad.len();
                let plen = plaintext_in_ciphertext_out.len();
                let tlen = tag_out.len();

                debug_assert!(alen <= Self::A_MAX);
                debug_assert!(plen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                let mut offset = self.calc_offset_0(nonce);
                let mut checksum = [0u8; Self::BLOCK_LEN];

                let n = plen / Self::BLOCK_LEN;
                for i in 0..n {
                                               
                    let chunk = &mut plaintext_in_ciphertext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    let block_idx = i + 1;

                    let ntz = block_idx.trailing_zeros() as usize;
                    let double;
                    if ntz > 30 {
                        let mut tmp = self.table[31];
                        for _ in 30..ntz {
                            tmp = dbl(u128::from_be_bytes(tmp)).to_be_bytes();
                        }
                        double = tmp;
                    } else {
                        double = self.table[ntz + 2];
                    }

                    xor_si128_inplace(&mut offset, &double);

                    let mut block = offset.clone();
                    xor_si128_inplace(&mut block, chunk);

                    self.cipher.encrypt(&mut block);

                    xor_si128_inplace(&mut checksum, chunk);
                    xor_si128_inplace(&mut block, &offset);
                    chunk.copy_from_slice(&block);
                }

                if plen % Self::BLOCK_LEN > 0 {
                                 
                    let remainder = &mut plaintext_in_ciphertext_out[n * Self::BLOCK_LEN..];

                    let double_z1 = self.table[0];
                    xor_si128_inplace(&mut offset, &double_z1);

                    let mut pad = offset.clone();
                    self.cipher.encrypt(&mut pad);

                    for i in 0..remainder.len() {
                        pad[i] ^= remainder[i];
                    }

                    for i in 0..remainder.len() {
                        checksum[i] ^= remainder[i];
                        remainder[i] = pad[i];
                    }
                    checksum[remainder.len()] ^= 0x80;
                }

                let double_z2 = self.table[1];
                xor_si128_inplace(&mut checksum, &offset);
                xor_si128_inplace(&mut checksum, &double_z2);

                let mut tag_block = checksum;
                self.cipher.encrypt(&mut tag_block);

                let aad_hash = self.hash(aad);
                xor_si128_inplace(&mut tag_block, &aad_hash);

                tag_out.copy_from_slice(&tag_block[..Self::TAG_LEN]);
            }

            pub fn decrypt_slice_detached(&self, nonce: &[u8], aad: &[u8], ciphertext_in_plaintext_out: &mut [u8], tag_in: &[u8]) -> bool {
                let alen = aad.len();
                let clen = ciphertext_in_plaintext_out.len();
                let tlen = tag_in.len();

                debug_assert!(alen <= Self::A_MAX);
                debug_assert!(clen <= Self::P_MAX);
                debug_assert!(tlen == Self::TAG_LEN);

                let mut offset = self.calc_offset_0(nonce);
                let mut checksum = [0u8; Self::BLOCK_LEN];

                let n = clen / Self::BLOCK_LEN;
                for i in 0..n {
                                               
                    let chunk = &mut ciphertext_in_plaintext_out[i * Self::BLOCK_LEN..i * Self::BLOCK_LEN + Self::BLOCK_LEN];
                    let block_idx = i + 1;

                    let ntz = block_idx.trailing_zeros() as usize;
                    let double;
                    if ntz > 30 {
                        let mut tmp = self.table[31];
                        for _ in 30..ntz {
                            tmp = dbl(u128::from_be_bytes(tmp)).to_be_bytes();
                        }
                        double = tmp;
                    } else {
                        double = self.table[ntz + 2];
                    }

                    xor_si128_inplace(&mut offset, &double);
                    xor_si128_inplace(chunk, &offset);

                    self.cipher.decrypt(chunk);

                    xor_si128_inplace(chunk, &offset);
                    xor_si128_inplace(&mut checksum, &chunk);
                }

                if clen % Self::BLOCK_LEN > 0 {
                                 
                    let remainder = &mut ciphertext_in_plaintext_out[n * Self::BLOCK_LEN..];

                    let double_z1 = self.table[0];
                    xor_si128_inplace(&mut offset, &double_z1);

                    let mut pad = offset.clone();
                    self.cipher.encrypt(&mut pad);

                    for i in 0..remainder.len() {
                        remainder[i] ^= pad[i];
                        checksum[i] ^= remainder[i];
                    }
                    checksum[remainder.len()] ^= 0x80;
                }

                xor_si128_inplace(&mut checksum, &offset);
                xor_si128_inplace(&mut checksum, &self.table[1]);
                
                let mut tag_block = checksum;
                self.cipher.encrypt(&mut tag_block);

                let aad_hash = self.hash(aad);
                xor_si128_inplace(&mut tag_block, &aad_hash);

                         
                constant_time_eq(tag_in, &tag_block[..Self::TAG_LEN])
            }
        }
    }
}


impl_block_cipher_with_ocb_mode!(Aes128OcbTag128, Aes128, 16);              
impl_block_cipher_with_ocb_mode!(Aes128OcbTag96,  Aes128, 12);              
impl_block_cipher_with_ocb_mode!(Aes128OcbTag64,  Aes128, 8);              

impl_block_cipher_with_ocb_mode!(Aes192OcbTag128, Aes192, 16);              
impl_block_cipher_with_ocb_mode!(Aes192OcbTag96,  Aes192, 12);              
impl_block_cipher_with_ocb_mode!(Aes192OcbTag64,  Aes192, 8);              

impl_block_cipher_with_ocb_mode!(Aes256OcbTag128, Aes256, 16);              
impl_block_cipher_with_ocb_mode!(Aes256OcbTag96,  Aes256, 12);              
impl_block_cipher_with_ocb_mode!(Aes256OcbTag64,  Aes256, 8);              



       
                                 
                                                                             
                                                                     
                                             
                                                                                  
                                            
                                    
                                                   
                                                                  
                                            

                                                                                               
                                                 
                            
                                                                          
                          
                                                            
 

       
                                 
                                  
                                                     
                                                                             

                                                                     
                                             
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       


                                                                     
                                                             
                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                                       


                                                                     
                                                             
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       


                                                                     
                                             
                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                                       


                                                                     
                                                                             
                                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                 


                                                                     
                                                                             
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       


                                                                     
                                             
                                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                 


                                                                     
                                                                                             
                                                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                 
    
                                                                     
                                                                                             
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       


                                                                     
                                             
                                                                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                 


                                                                     
                                                                                  
                            
                                                                                  
                            
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                                 


                                                                     
                                                                                  
                            
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
    

                                                                     
                                             
                                                                                  
                            
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                                 


                                                                     
                                                                                  
                                            
                                                                                  
                                            
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                 
                                 


                                                                     
                                                                                  
                                            
                                             
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       

    
                                                                     
                                             
                                                                                  
                                            
                                    
                                                   
                                                                  
                                            
                                                                
                                                                                                       
                                                 
                                 
 