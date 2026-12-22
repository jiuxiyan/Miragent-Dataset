// Copyright (c) 2013-2015 Sandstorm Development Group, Inc. and contributors
// Licensed under the MIT License:
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
// THE SOFTWARE.

#![allow(clippy::bool_assert_comparison)]

use crate::private::layout::PointerReader;

fn test_at_alignments(words: &[crate::Word], verify: &dyn Fn(PointerReader)) {
    verify(unsafe { PointerReader::get_root_unchecked(words.as_ptr() as *const u8) });

    #[cfg(all(feature = "unaligned", feature = "alloc"))]
    {
        let mut unaligned_data = alloc::vec::Vec::with_capacity((words.len() + 1) * 8);
        for offset in 0..8 {
            unaligned_data.clear();
            unaligned_data.resize(offset, 0);
            unaligned_data.extend(crate::Word::words_to_bytes(words));
            verify(unsafe {
                PointerReader::get_root_unchecked((unaligned_data[offset..]).as_ptr())
            });
        }
    }
}

       
                             
                                 
                                                                    
                                                                    
      

                                      
                                      
                                                      

                                                                           
                                                                                               

                                                                   
                                                                   
                                                                                               

                                                               
                                                               
                                                               
                                                               
                                                                                                  
                                                                                     

                
                                                   
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    
                                                    

                                                   
                                                   
                                                     
                                                     
                                                     
                                                    
                                                     
                                                     

                                                    
                                                                                             
     
 

       
                
                                 
                                
                    

                                 
                                                                    
                                                                    
      

                                      
                                              
                                                     
                                             

                                   
                                                                     
                      

                                     
                                                
                                                 
                                                
                                                 
                                                
                                                
                                                
                                                 
                                                 
                                                

                    
                                                                                                    

                                     
                                        
                                         
                                        
                                         
                                        
                                        
                                        
                                         
                                         
                                        
     
 

       
                  
                                 
                                                                   
                                                                   
                                                                   
                                                                   
      

                                      
                                              
                                                                       
     
 

       
                       
                                 
                                                                                          
                                                                                     
                                                                   
                                                                   
                                                                   
      

                                                                                
                                                                        
                                                                                       
                                                                               

                                      
                                              
                                                                       
     
 

       
                             
                                 
                              
                                                                    
                                                 
                                                                    
              
                                                                    
      

                                      
                                              
                                                                       
     
 
