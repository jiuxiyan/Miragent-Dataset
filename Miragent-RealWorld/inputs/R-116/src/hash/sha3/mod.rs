                                                              
                                                           
   
         
                                                              


           
                                 
   
                                                           
   
         
                        
                            
   
          
                                                               
   
         
                                    
                                      
#[allow(dead_code)]
#[inline]
fn sha3_pad(mlen_bits: usize, x: usize) -> usize {
    let plen_bits = x - (mlen_bits + 2) % x + 2;
    debug_assert_eq!(plen_bits % 8, 0);
                        
    let plen = plen_bits / 8;
    debug_assert!(plen > 1);
    plen
}