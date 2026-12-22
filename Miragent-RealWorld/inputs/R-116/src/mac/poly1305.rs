                               
                                                  
   
                                                                       
                                                                        
                                                                 
   
                                              
                                            
   
         
                                                                           
   
                  
                                                                                 
   


                                                
                                                    
#[derive(Clone)]
pub struct Poly1305 {
    r        : [u32; 5],                                  
    h        : [u32; 5],
    pad      : [u32; 4],                                   
}

impl core::fmt::Debug for Poly1305 {
    fn fmt(&self, f: &mut core::fmt::Formatter) -> core::fmt::Result {
        f.debug_struct("Poly1305").finish()
    }
}

impl Poly1305 {
    pub const KEY_LEN: usize   = 32;
    pub const BLOCK_LEN: usize = 16;
    pub const TAG_LEN: usize   = 16;

    
    pub fn new(key: &[u8]) -> Self {
                                 
        debug_assert!(key.len() >= Self::KEY_LEN);

        let h       = [0u32; 5];
        let mut r   = [0u32; 5];
        let mut pad = [0u32; 4];

                                                 
        r[0] =  u32::from_le_bytes([key[ 0], key[ 1], key[ 2], key[ 3]])       & 0x3ffffff;
        r[1] = (u32::from_le_bytes([key[ 3], key[ 4], key[ 5], key[ 6]]) >> 2) & 0x3ffff03;
        r[2] = (u32::from_le_bytes([key[ 6], key[ 7], key[ 8], key[ 9]]) >> 4) & 0x3ffc0ff;
        r[3] = (u32::from_le_bytes([key[ 9], key[10], key[11], key[12]]) >> 6) & 0x3f03fff;
        r[4] = (u32::from_le_bytes([key[12], key[13], key[14], key[15]]) >> 8) & 0x00fffff;

                             
        pad[0] = u32::from_le_bytes([key[16], key[17], key[18], key[19]]);
        pad[1] = u32::from_le_bytes([key[20], key[21], key[22], key[23]]);
        pad[2] = u32::from_le_bytes([key[24], key[25], key[26], key[27]]);
        pad[3] = u32::from_le_bytes([key[28], key[29], key[30], key[31]]);

        Self { r, h, pad, }
    }

    #[inline]
    fn block(&mut self, m: &[u8], hibit: u32) {
        debug_assert_eq!(m.len(), Self::BLOCK_LEN);
        
        let r0 = self.r[0];
        let r1 = self.r[1];
        let r2 = self.r[2];
        let r3 = self.r[3];
        let r4 = self.r[4];

        let s1 = r1 * 5;
        let s2 = r2 * 5;
        let s3 = r3 * 5;
        let s4 = r4 * 5;

        let mut h0 = self.h[0];
        let mut h1 = self.h[1];
        let mut h2 = self.h[2];
        let mut h3 = self.h[3];
        let mut h4 = self.h[4];

                 
        h0 += (u32::from_le_bytes([m[ 0], m[ 1], m[ 2], m[ 3]])     ) & 0x3ffffff;
        h1 += (u32::from_le_bytes([m[ 3], m[ 4], m[ 5], m[ 6]]) >> 2) & 0x3ffffff;
        h2 += (u32::from_le_bytes([m[ 6], m[ 7], m[ 8], m[ 9]]) >> 4) & 0x3ffffff;
        h3 += (u32::from_le_bytes([m[ 9], m[10], m[11], m[12]]) >> 6) & 0x3ffffff;
        h4 += (u32::from_le_bytes([m[12], m[13], m[14], m[15]]) >> 8) | hibit;

                 
        let     d0 = (h0 as u64 * r0 as u64) 
                   + (h1 as u64 * s4 as u64) 
                   + (h2 as u64 * s3 as u64) 
                   + (h3 as u64 * s2 as u64) 
                   + (h4 as u64 * s1 as u64);
        let mut d1 = (h0 as u64 * r1 as u64) 
                   + (h1 as u64 * r0 as u64) 
                   + (h2 as u64 * s4 as u64) 
                   + (h3 as u64 * s3 as u64) 
                   + (h4 as u64 * s2 as u64);
        let mut d2 = (h0 as u64 * r2 as u64) 
                   + (h1 as u64 * r1 as u64) 
                   + (h2 as u64 * r0 as u64) 
                   + (h3 as u64 * s4 as u64) 
                   + (h4 as u64 * s3 as u64);
        let mut d3 = (h0 as u64 * r3 as u64) 
                   + (h1 as u64 * r2 as u64) 
                   + (h2 as u64 * r1 as u64) 
                   + (h3 as u64 * r0 as u64) 
                   + (h4 as u64 * s4 as u64);
        let mut d4 = (h0 as u64 * r4 as u64) 
                   + (h1 as u64 * r3 as u64) 
                   + (h2 as u64 * r2 as u64) 
                   + (h3 as u64 * r1 as u64) 
                   + (h4 as u64 * r0 as u64);

                           
        let mut c : u32;
                        c = (d0 >> 26) as u32; h0 = d0 as u32 & 0x3ffffff;
        d1 += c as u64; c = (d1 >> 26) as u32; h1 = d1 as u32 & 0x3ffffff;
        d2 += c as u64; c = (d2 >> 26) as u32; h2 = d2 as u32 & 0x3ffffff;
        d3 += c as u64; c = (d3 >> 26) as u32; h3 = d3 as u32 & 0x3ffffff;
        d4 += c as u64; c = (d4 >> 26) as u32; h4 = d4 as u32 & 0x3ffffff;
        h0 += c * 5;    c = h0 >> 26; h0 = h0 & 0x3ffffff;
        h1 += c;

        self.h[0] = h0;
        self.h[1] = h1;
        self.h[2] = h2;
        self.h[3] = h3;
        self.h[4] = h4;
    }

                
                                         
                                                     

                                      
                             

                             
                                       
         

                     
                                                           
                                                       
                                    

                                          
         
     

    pub fn update(&mut self, m: &[u8]) {
        let chunks = m.chunks_exact(Self::BLOCK_LEN);

        let rem  = chunks.remainder();
        let rlen = rem.len();

        for chunk in chunks {
            self.block(chunk, 1 << 24);
        }

        if rlen > 0 {
            let mut padding_block = [0u8; Self::BLOCK_LEN];
            padding_block[..rlen].copy_from_slice(rem);
            self.block(&padding_block, 1 << 24);
        }
    }

    pub fn finalize(self) -> [u8; Self::TAG_LEN] {
                        
        let mut h0 = self.h[0];
        let mut h1 = self.h[1];
        let mut h2 = self.h[2];
        let mut h3 = self.h[3];
        let mut h4 = self.h[4];

        let mut c : u32;
                     c = h1 >> 26; h1 = h1 & 0x3ffffff;
        h2 +=     c; c = h2 >> 26; h2 = h2 & 0x3ffffff;
        h3 +=     c; c = h3 >> 26; h3 = h3 & 0x3ffffff;
        h4 +=     c; c = h4 >> 26; h4 = h4 & 0x3ffffff;
        h0 += c * 5; c = h0 >> 26; h0 = h0 & 0x3ffffff;
        h1 +=     c;

                         
        let mut g0 = h0.wrapping_add(5); c = g0 >> 26; g0 &= 0x3ffffff;
        let mut g1 = h1.wrapping_add(c); c = g1 >> 26; g1 &= 0x3ffffff;
        let mut g2 = h2.wrapping_add(c); c = g2 >> 26; g2 &= 0x3ffffff;
        let mut g3 = h3.wrapping_add(c); c = g3 >> 26; g3 &= 0x3ffffff;
        let mut g4 = h4.wrapping_add(c).wrapping_sub(1 << 26);

                                                 
        let mut mask = (g4 >> (32 - 1)).wrapping_sub(1);
        g0 &= mask;
        g1 &= mask;
        g2 &= mask;
        g3 &= mask;
        g4 &= mask;
        mask = !mask;
        h0 = (h0 & mask) | g0;
        h1 = (h1 & mask) | g1;
        h2 = (h2 & mask) | g2;
        h3 = (h3 & mask) | g3;
        h4 = (h4 & mask) | g4;

                          
        h0 = ((h0      ) | (h1 << 26)) & 0xffffffff;
        h1 = ((h1 >>  6) | (h2 << 20)) & 0xffffffff;
        h2 = ((h2 >> 12) | (h3 << 14)) & 0xffffffff;
        h3 = ((h3 >> 18) | (h4 <<  8)) & 0xffffffff;

                                        
        let mut f : u64;
        f = h0 as u64 + self.pad[0] as u64            ; h0 = f as u32;
        f = h1 as u64 + self.pad[1] as u64 + (f >> 32); h1 = f as u32;
        f = h2 as u64 + self.pad[2] as u64 + (f >> 32); h2 = f as u32;
        f = h3 as u64 + self.pad[3] as u64 + (f >> 32); h3 = f as u32;

                                       
        let mut tag = [0u8; Self::TAG_LEN];
        tag[ 0.. 4].copy_from_slice(&h0.to_le_bytes());
        tag[ 4.. 8].copy_from_slice(&h1.to_le_bytes());
        tag[ 8..12].copy_from_slice(&h2.to_le_bytes());
        tag[12..16].copy_from_slice(&h3.to_le_bytes());

        tag
    }
}


       
                          
                                                                                   
                                             
                                                        
                                                        
      
                                           
                            
    
                           
                               
     
                           
                               
     

                                           
                           

                                              
 

       
                    
                                               
                                                        
               
                                                        
                                                        
                                                        
                                                       
      
                   
                                                                                                        
                                                                                                        
                    
      
                        
                                                        
                                                        
      

                                           
                               
                                                    
 


