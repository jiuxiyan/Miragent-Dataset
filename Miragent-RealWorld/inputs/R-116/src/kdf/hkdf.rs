                                                               
                                        
use crate::mac::{ HmacMd2, HmacMd4, HmacMd5, HmacSm3, HmacSha1, HmacSha224, HmacSha256, HmacSha384, HmacSha512, };


macro_rules! impl_hkdf_with_hmac {
    ($name:tt, $hmac:tt) => {
        #[derive(Clone)]
        pub struct $name {
            prk: [u8; Self::TAG_LEN],
        }

        impl $name {
            pub const BLOCK_LEN: usize = $hmac::BLOCK_LEN;
            pub const TAG_LEN: usize   = $hmac::TAG_LEN;


            pub fn new(salt: &[u8], ikm: &[u8]) -> Self {
                                                 
                                             
                let prk = if salt.is_empty() {
                    let salt = [0u8; Self::TAG_LEN];
                    $hmac::oneshot(&salt, ikm)
                } else {
                    $hmac::oneshot(salt, ikm)
                };

                Self { prk }
            }

            pub fn prk(&self) -> &[u8; Self::TAG_LEN] {
                &self.prk
            }
            
            pub fn from_prk(prk_in: &[u8]) -> Self {
                assert_eq!(prk_in.len(), Self::TAG_LEN);
                
                let mut prk = [0u8; Self::TAG_LEN];
                prk.copy_from_slice(prk_in);
                
                Self { prk }
            }
            
            pub fn expand(&self, info: &[u8], okm: &mut [u8]) {
                self.expand_multi_info(&[info], okm)
            }

            pub fn expand_multi_info(&self, info_components: &[&[u8]], okm: &mut [u8]) {
                assert!(okm.len() <= Self::TAG_LEN * 255);
                                                   
                   
                                      
                                                      
                                            
                   
                         
                                                    
                                                            
                                                            
                                                            
                      
                   
                                                                                
                                 
                let n = okm.len() / Self::TAG_LEN;
                let r = okm.len() % Self::TAG_LEN;

                if r > 0 {
                    assert!(n < core::u8::MAX as usize);
                } else {
                    assert!(n <= core::u8::MAX as usize);
                }

                let mut hmac = $hmac::new(&self.prk);
                for info in info_components.iter() {
                    hmac.update(info);
                }
                hmac.update(&[1]);

                let mut t = hmac.finalize();
                let len = core::cmp::min(okm.len(), t.len());
                okm[0..len].copy_from_slice(&t[..len]);

                for i in 1u8..n as u8 {
                    let mut hmac = $hmac::new(&self.prk);
                    hmac.update(&t);
                    for info in info_components.iter() {
                        hmac.update(info);
                    }
                    hmac.update(&[i + 1]);
                    
                    t = hmac.finalize();

                    let offset = i as usize * Self::TAG_LEN;
                    okm[offset..offset + Self::TAG_LEN].copy_from_slice(&t);
                }
                
                             
                if n > 0 && r > 0 {
                    let mut hmac = $hmac::new(&self.prk);
                    hmac.update(&t);
                    for info in info_components.iter() {
                        hmac.update(info);
                    }
                    hmac.update(&[n as u8 + 1]);
                    
                    t = hmac.finalize();
                    
                                                                                    
                    let last_okm = &mut okm[n * Self::TAG_LEN..];
                    let len = core::cmp::min(last_okm.len(), Self::TAG_LEN);
                    
                    last_okm[..len].copy_from_slice(&t[..len]);
                }
            }

            pub fn oneshot(salt: &[u8], ikm: &[u8], info: &[u8], okm: &mut [u8]) {
                let hkdf = Self::new(salt, ikm);
                hkdf.expand(info, okm);
            }
        }
    }
}


impl_hkdf_with_hmac!(HkdfMd2, HmacMd2);
impl_hkdf_with_hmac!(HkdfMd4, HmacMd4);
impl_hkdf_with_hmac!(HkdfMd5, HmacMd5);
impl_hkdf_with_hmac!(HkdfSm3, HmacSm3);
        
impl_hkdf_with_hmac!(HkdfSha1, HmacSha1);
        
impl_hkdf_with_hmac!(HkdfSha224, HmacSha224);
impl_hkdf_with_hmac!(HkdfSha256, HmacSha256);
impl_hkdf_with_hmac!(HkdfSha384, HmacSha384);
impl_hkdf_with_hmac!(HkdfSha512, HmacSha512);
        



            
                                  
                                                                                     
                            
 

       
                
                                
                                                     

                  
                                                                        
                                                       
                                                 
                      

                              
                               
                               

                                            
                                                                                                                               

                                 
                                 
                         
                                                                                                                           


                  
                                                            
                                 
                                 
                                 
                                 
   
                                                             
                                 
                                 
                                 
                                 
   
                                                             
                                 
                                 
                                 
                                 
   
                      

                                 
                                                      

                                                                     
                                 
                                 
                                 
                                 
     
   

                  
                                                                          
                  
                  
                      

                                 
                                                      

                                                                     
                                 
                     
   

                  
                                                    
                                                         
                                                   
                      

                                 
                                                    

                                                                     
                                 
                     
   

                  
                                                            
                                 
                                 
                                 
                                 
   
                                                             
                                 
                                 
                                 
                                 
   
                                                             
                                 
                                 
                                 
                                 
   
                      

                                 
                                                    
                                                                     
                                 
                                 
                                 
                                 
     
   

                  
                                                                          
                  
                  
                      

                                 
                                                    
                                                                     
                                 
                     
   

                  
                                                                          
                                                           
                  
                  
                      

                                 
                                                    
                                                                     
                                 
                     
   
 

