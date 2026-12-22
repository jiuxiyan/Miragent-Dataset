//! Planned background data integrity scrubber. It is not implemented yet.
//!
//! This module is compiled only for tests. Nothing starts it, so no database verifies its
//! blocks in the background. The intended design is to trickle through SSTable blocks,
//! validating inline checksums to detect silent hardware bit-rot or media corruption.

use std::sync::atomic::{AtomicBool, Ordering};

            
                         
            
                                 

pub struct Scrubber {
	running: AtomicBool,
}

impl Default for Scrubber {
	fn default() -> Self {
		Self::new()
	}
}

impl Scrubber {
	pub fn new() -> Self {
		Self {
			running: AtomicBool::new(false),
		}
	}

	/// Validates all blocks within a single SSTable. Returns count of verified blocks.
	            
	                                                                  
                       
                                                                            
                                                                                         
                                                                                    
                              
                            
                                           
                                    
                                      
                 
                      
   
              
  

	/// Checks whether the background scrubber is currently active.
	pub fn is_running(&self) -> bool {
		self.running.load(Ordering::Acquire)
	}

	/// Signals the scrubber to stop.
	pub fn stop(&self) {
		self.running.store(false, Ordering::Release);
	}
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use super::*;

	       
	                              
                                 
                                  
                  
                                  
  

	       
	                                
                                         
                                                 
                                  
                       
     
                                          
                                                       
                  
                                                                                     
                   
                                   
                                       
                   
                                
     
                                                            
   
                           

                                                         
                                                                
                                              
                                                                   

                                 
                                                    
                     
  
}
