#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub(super) struct Bits64(u64);

impl Bits64 {
    const N: usize = 64;

    pub fn new(v: impl IntoIterator<Item = bool>) -> Self {
        let mut bits = Self::zeros();
        let mut n = 0;
        for bit in v {
            if bit {
                bits.set_bit_at(n);
            } else {
                bits.unset_bit_at(n);
            };
            n += 1;
        }
        assert_eq!(n, Self::N);
        bits
    }
    pub fn zeros() -> Self {
        Self(0)
    }
    #[allow(dead_code)]
    pub fn to_bitarray(self) -> [bool; Self::N] {
        let mut bits = [false; Self::N];
        for (n, bit) in bits.iter_mut().enumerate() {
            *bit = self.bit_at(n)
        }
        bits
    }
    pub fn hamming_distance(self, other: Bits64) -> u32 {
        self.xor(other).0.count_ones()
    }
    fn xor(self, other: Self) -> Self {
        Self(self.0 ^ other.0)
    }
    fn bit_at(self, n: usize) -> bool {
        assert!(n < Self::N);
        let bit = self.0 & (1 << n);
        bit != 0
    }
    fn set_bit_at(&mut self, n: usize) {
        assert!(n < Self::N);
        self.0 |= 1 << n;
    }
    fn unset_bit_at(&mut self, n: usize) {
        assert!(n < Self::N);
        self.0 &= !(1 << n);
    }
}

            
           
                                  

                 

           
                          
                                       
                           
                                    
                           
                                        
                             
                                    
                             
                                          

                           
                                    
     
           
                        
                                       
                    
                    
                                  
                                          
     
           
                          
                            

                               
                    
                                              
                    
                                                  
     
           
                   
                               
                            
                                            
                                    
     

           
                    
                            
                                              
                                   
     
 
