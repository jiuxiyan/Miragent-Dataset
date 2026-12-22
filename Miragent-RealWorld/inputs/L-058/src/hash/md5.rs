                                   
                                      
   
                                            
   
                                                                                
                                                                                                     
use core::convert::TryFrom;

                                                                           
                           
                                                
             
                    
#[allow(dead_code)]
const K64: [u32; 64] = [
    0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee,
    0xf57c0faf, 0x4787c62a, 0xa8304613, 0xfd469501,
    0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be,
    0x6b901122, 0xfd987193, 0xa679438e, 0x49b40821,
    0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa,
    0xd62f105d, 0x02441453, 0xd8a1e681, 0xe7d3fbc8,
    0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed,
    0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a,
    0xfffa3942, 0x8771f681, 0x6d9d6122, 0xfde5380c,
    0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70,
    0x289b7ec6, 0xeaa127fa, 0xd4ef3085, 0x04881d05,
    0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665,
    0xf4292244, 0x432aff97, 0xab9423a7, 0xfc93a039,
    0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1,
    0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1,
    0xf7537e82, 0xbd3af235, 0x2ad7d2bb, 0xeb86d391,
];

                                          
const S11: u32 = 7;
const S12: u32 = 12;
const S13: u32 = 17;
const S14: u32 = 22;

const S21: u32 = 5;
const S22: u32 = 9;
const S23: u32 = 14;
const S24: u32 = 20;

const S31: u32 = 4;
const S32: u32 = 11;
const S33: u32 = 16;
const S34: u32 = 23;

const S41: u32 = 6;
const S42: u32 = 10;
const S43: u32 = 15;
const S44: u32 = 21;

#[allow(dead_code)]
const S64: [u32; 64] = [
    7, 12, 17, 22,  7, 12, 17, 22,  7, 12, 17, 22,  7, 12, 17, 22,
    5,  9, 14, 20,  5,  9, 14, 20,  5,  9, 14, 20,  5,  9, 14, 20,
    4, 11, 16, 23,  4, 11, 16, 23,  4, 11, 16, 23,  4, 11, 16, 23,
    6, 10, 15, 21,  6, 10, 15, 21,  6, 10, 15, 21,  6, 10, 15, 21,
];

                       
const INITIAL_STATE: [u32; 4] = [ 0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476 ];


pub fn md5<T: AsRef<[u8]>>(data: T) -> [u8; Md5::DIGEST_LEN] {
    Md5::oneshot(data)
}

#[derive(Clone)]
pub struct Md5 {
    buffer: [u8; Self::BLOCK_LEN],
    state: [u32; 4],
    len: u64,                  
    offset: usize,
}

impl Md5 {
    pub const BLOCK_LEN: usize  = 64;
    pub const DIGEST_LEN: usize = 16;

    const BLOCK_LEN_BITS: u64   = Self::BLOCK_LEN as u64 * 8;
    const MLEN_SIZE: usize      = core::mem::size_of::<u64>();
    const MLEN_SIZE_BITS: u64   = Self::MLEN_SIZE as u64 * 8;
    const MAX_PAD_LEN: usize    = Self::BLOCK_LEN + Self::MLEN_SIZE as usize;


    pub fn new() -> Self {
        Self {
            buffer: [0u8; Self::BLOCK_LEN],
            state: INITIAL_STATE,
            len: 0,
            offset: 0,
        }
    }

    pub fn update(&mut self, data: &[u8]) {
        let mut i = 0usize;
        while i < data.len() {
            if self.offset < Self::BLOCK_LEN {
                self.buffer[self.offset] = data[i];
                self.offset += 1;
                i += 1;
            }
            
            if self.offset == Self::BLOCK_LEN {
                transform(&mut self.state, &self.buffer);
                self.offset = 0;
                self.len += Self::BLOCK_LEN as u64;
            }
        }
    }

    pub fn finalize(mut self) -> [u8; Self::DIGEST_LEN] {
        let mlen = self.len + self.offset as u64;             
        let mlen_bits = mlen * 8;                            
        
                           
        let plen_bits = Self::BLOCK_LEN_BITS - (mlen_bits + Self::MLEN_SIZE_BITS + 1) % Self::BLOCK_LEN_BITS + 1;
                            
        let plen = plen_bits / 8;
        debug_assert_eq!(plen_bits % 8, 0);
        debug_assert!(plen > 1);
        debug_assert_eq!((mlen + plen + Self::MLEN_SIZE as u64) % Self::BLOCK_LEN as u64, 0);

                                                                                           
        let plen = usize::try_from(plen).unwrap();

        let mut padding: [u8; Self::MAX_PAD_LEN] = [0u8; Self::MAX_PAD_LEN];
        padding[0] = 0x80;

        let mlen_octets: [u8; Self::MLEN_SIZE] = mlen_bits.to_le_bytes();
        padding[plen..plen + Self::MLEN_SIZE].copy_from_slice(&mlen_octets);
        
        let data = &padding[..plen + Self::MLEN_SIZE];
        self.update(data);

                                                                                                                                         
        debug_assert_eq!(self.offset, 0);
        
        
        let mut output = [0u8; Self::DIGEST_LEN];
        output[ 0.. 4].copy_from_slice(&self.state[0].to_le_bytes());
        output[ 4.. 8].copy_from_slice(&self.state[1].to_le_bytes());
        output[ 8..12].copy_from_slice(&self.state[2].to_le_bytes());
        output[12..16].copy_from_slice(&self.state[3].to_le_bytes());
        output
    }
    
    pub fn oneshot<T: AsRef<[u8]>>(data: T) -> [u8; Self::DIGEST_LEN] {
        let mut m = Self::new();
        m.update(data.as_ref());
        m.finalize()
    }
}


macro_rules! F {
    ($b:expr, $c:expr, $d:expr) => (
        ( ($b) & ($c) ) | ( !($b) & ($d) )
    )
}
macro_rules! G {
    ($b:expr, $c:expr, $d:expr) => (
        ( ($b) & ($d) ) | ( ($c) & !($d) )
    )
}
macro_rules! H {
    ($b:expr, $c:expr, $d:expr) => (
        ($b) ^ ($c) ^ ($d)
    )
}
macro_rules! I {
    ($b:expr, $c:expr, $d:expr) => (
        ($c) ^ ( ($b) | !($d) )
    )
}
macro_rules! FF {
    ($a:expr, $b:expr, $c:expr, $d:expr, $x:expr, $s:expr, $ac:expr) => (
        ($a) = ($a).wrapping_add(F!($b, $c, $d))
                    .wrapping_add($x)
                    .wrapping_add($ac)
                    .rotate_left($s)
                    .wrapping_add($b);
    )
}
macro_rules! GG {
    ($a:expr, $b:expr, $c:expr, $d:expr, $x:expr, $s:expr, $ac:expr) => (
        ($a) = ($a).wrapping_add(G!($b, $c, $d))
                    .wrapping_add($x)
                    .wrapping_add($ac)
                    .rotate_left($s)
                    .wrapping_add($b);
    )
}
macro_rules! HH {
    ($a:expr, $b:expr, $c:expr, $d:expr, $x:expr, $s:expr, $ac:expr) => (
        ($a) = ($a).wrapping_add(H!($b, $c, $d))
                    .wrapping_add($x)
                    .wrapping_add($ac)
                    .rotate_left($s)
                    .wrapping_add($b);
    )
}
macro_rules! II {
    ($a:expr, $b:expr, $c:expr, $d:expr, $x:expr, $s:expr, $ac:expr) => (
        ($a) = ($a).wrapping_add(I!($b, $c, $d))
                    .wrapping_add($x)
                    .wrapping_add($ac)
                    .rotate_left($s)
                    .wrapping_add($b);
    )
}

#[inline]
fn transform(state: &mut [u32; 4], block: &[u8]) {
    debug_assert_eq!(state.len(), 4);
    debug_assert_eq!(block.len(), Md5::BLOCK_LEN);

    let mut w = [0u32; 16];
    for i in 0..16 {
        w[i] = u32::from_le_bytes([
            block[i*4 + 0], block[i*4 + 1],
            block[i*4 + 2], block[i*4 + 3],
        ]);
    }

    let mut a = state[0];
    let mut b = state[1];
    let mut c = state[2];
    let mut d = state[3];

              
    FF!{a, b, c, d, w[ 0], S11, 0xd76aa478};        
    FF!(d, a, b, c, w[ 1], S12, 0xe8c7b756);        
    FF!(c, d, a, b, w[ 2], S13, 0x242070db);        
    FF!(b, c, d, a, w[ 3], S14, 0xc1bdceee);        
    FF!(a, b, c, d, w[ 4], S11, 0xf57c0faf);        
    FF!(d, a, b, c, w[ 5], S12, 0x4787c62a);        
    FF!(c, d, a, b, w[ 6], S13, 0xa8304613);        
    FF!(b, c, d, a, w[ 7], S14, 0xfd469501);        
    FF!(a, b, c, d, w[ 8], S11, 0x698098d8);        
    FF!(d, a, b, c, w[ 9], S12, 0x8b44f7af);         
    FF!(c, d, a, b, w[10], S13, 0xffff5bb1);         
    FF!(b, c, d, a, w[11], S14, 0x895cd7be);         
    FF!(a, b, c, d, w[12], S11, 0x6b901122);         
    FF!(d, a, b, c, w[13], S12, 0xfd987193);         
    FF!(c, d, a, b, w[14], S13, 0xa679438e);         
    FF!(b, c, d, a, w[15], S14, 0x49b40821);         

              
    GG!(a, b, c, d, w[ 1], S21, 0xf61e2562);         
    GG!(d, a, b, c, w[ 6], S22, 0xc040b340);         
    GG!(c, d, a, b, w[11], S23, 0x265e5a51);         
    GG!(b, c, d, a, w[ 0], S24, 0xe9b6c7aa);         
    GG!(a, b, c, d, w[ 5], S21, 0xd62f105d);         
    GG!(d, a, b, c, w[10], S22,  0x2441453);         
    GG!(c, d, a, b, w[15], S23, 0xd8a1e681);         
    GG!(b, c, d, a, w[ 4], S24, 0xe7d3fbc8);         
    GG!(a, b, c, d, w[ 9], S21, 0x21e1cde6);         
    GG!(d, a, b, c, w[14], S22, 0xc33707d6);         
    GG!(c, d, a, b, w[ 3], S23, 0xf4d50d87);         
    GG!(b, c, d, a, w[ 8], S24, 0x455a14ed);         
    GG!(a, b, c, d, w[13], S21, 0xa9e3e905);         
    GG!(d, a, b, c, w[ 2], S22, 0xfcefa3f8);         
    GG!(c, d, a, b, w[ 7], S23, 0x676f02d9);         
    GG!(b, c, d, a, w[12], S24, 0x8d2a4c8a);         

              
    HH!(a, b, c, d, w[ 5], S31, 0xfffa3942);         
    HH!(d, a, b, c, w[ 8], S32, 0x8771f681);         
    HH!(c, d, a, b, w[11], S33, 0x6d9d6122);         
    HH!(b, c, d, a, w[14], S34, 0xfde5380c);         
    HH!(a, b, c, d, w[ 1], S31, 0xa4beea44);         
    HH!(d, a, b, c, w[ 4], S32, 0x4bdecfa9);         
    HH!(c, d, a, b, w[ 7], S33, 0xf6bb4b60);         
    HH!(b, c, d, a, w[10], S34, 0xbebfbc70);         
    HH!(a, b, c, d, w[13], S31, 0x289b7ec6);         
    HH!(d, a, b, c, w[ 0], S32, 0xeaa127fa);         
    HH!(c, d, a, b, w[ 3], S33, 0xd4ef3085);         
    HH!(b, c, d, a, w[ 6], S34,  0x4881d05);         
    HH!(a, b, c, d, w[ 9], S31, 0xd9d4d039);         
    HH!(d, a, b, c, w[12], S32, 0xe6db99e5);         
    HH!(c, d, a, b, w[15], S33, 0x1fa27cf8);         
    HH!(b, c, d, a, w[ 2], S34, 0xc4ac5665);         

              
    II!(a, b, c, d, w[ 0], S41, 0xf4292244);         
    II!(d, a, b, c, w[ 7], S42, 0x432aff97);         
    II!(c, d, a, b, w[14], S43, 0xab9423a7);         
    II!(b, c, d, a, w[ 5], S44, 0xfc93a039);         
    II!(a, b, c, d, w[12], S41, 0x655b59c3);         
    II!(d, a, b, c, w[ 3], S42, 0x8f0ccc92);         
    II!(c, d, a, b, w[10], S43, 0xffeff47d);         
    II!(b, c, d, a, w[ 1], S44, 0x85845dd1);         
    II!(a, b, c, d, w[ 8], S41, 0x6fa87e4f);         
    II!(d, a, b, c, w[15], S42, 0xfe2ce6e0);         
    II!(c, d, a, b, w[ 6], S43, 0xa3014314);         
    II!(b, c, d, a, w[13], S44, 0x4e0811a1);         
    II!(a, b, c, d, w[ 4], S41, 0xf7537e82);         
    II!(d, a, b, c, w[11], S42, 0xbd3af235);         
    II!(c, d, a, b, w[ 2], S43, 0x2ad7d2bb);         
    II!(b, c, d, a, w[ 9], S44, 0xeb86d391);         

                        
                        
                            
                                               
                    
                           
                                         

                                                                       
                    
                    
                    
                                          
                                
                                        
                                                
                 
                 
                 
                                                     
        
                             
                                               
                                    
                           
                                                          

                                
                                        
                                                
                 
                 
                 
                                                     
        
                             
                                
                                    
                           
                                                          

                                
                                        
                                                
                 
                 
                 
                                                     
        
                             
                                       
                                
                           
                                                      

                                
                                        
                                                
                 
                 
                 
                                                     
        

    state[0] = state[0].wrapping_add(a);
    state[1] = state[1].wrapping_add(b);
    state[2] = state[2].wrapping_add(c);
    state[3] = state[3].wrapping_add(d);
}


       
               
                     
                                                       
                                           
                                  
                                
                                                      
         
         
     

                                     
                                                  
                                                   
                                                     
                                                                
                                                                            
                                                                                                                
                                                                                                                                  
      
                                
                                                          
                                       
     
 

       
                                 
                     
                                                                                           
                                          
 
       
                                   
                                                                                 
                                                                                            
                                          
 
       
                            
                                   
                                                                                          
                                           
 