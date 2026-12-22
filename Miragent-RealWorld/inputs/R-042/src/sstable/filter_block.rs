use std::sync::Arc;

use crate::FilterPolicy;

            
                                            
            
                                               
const FILTER_META_LENGTH: usize = 5; // 4bytes filter offsets length + 1bytes base log

// A writer for the LEGACY (pre-partitioned-filter) monolithic filter block
// format. Production code no longer writes this format — new SSTs carry
// partitioned filters (see partitioned_filter.rs) — but the READER below
// stays: every store written before the change holds filter blocks in this
// format, and they are read forever without migration. The writer is kept
// under cfg(test) so tests can construct legacy-format blocks.
            
                   
                                     
                                                                              
                                                                                  
                                                         
                                                                                   
 

            
                   
                        
                                                                    
                                                           
        
          
                
                          
                   
   
  

                                                                            
                                               
                           
                      
  

                                                                              
                            
                                                            
                                                                                              
                                         
                                              
                                                                                        
                                                  
                                                                          
                                    
   
  

                                                                                
           
                                
                                                                                             
                           
                                                             
    

                                                                                              
                                                                                    

                                                                             
  

                                          
                                           
                    
  

                                                                               
            
                                            
                            
                                                                             
    

                                
                                                 
                            
                                                                                           
                                              
                           

                                             
                                     
                                                             
           
   
                                                          
                                                                             
          
                                                 
                                      

        
  
 

#[derive(Clone)]
pub(crate) struct FilterBlockReader {
	policy: Arc<dyn FilterPolicy>, // The filter policy used for checking keys against filters.
	data: Vec<u8>,                 // The entire filter block data.
	filter_offsets: Vec<u32>,      // Offsets for each filter within the `data`.
	base_lg: u32,                  // The base log2 value used to calculate block index.
}

impl FilterBlockReader {
	// Constructs a new `FilterBlockReader` from the given filter block data and
	// filter policy.
	pub(crate) fn new(data: Vec<u8>, policy: Arc<dyn FilterPolicy>) -> Self {
		let n = data.len();
		let base_lg = data[n - 1] as u32; // The last byte is the base log2 value.
		let num_offset = u32::from_le_bytes(
			data[n - FILTER_META_LENGTH..n - 1].try_into().expect("slice length must be 4"),
		) as usize; // The offsets start 5 bytes from the end.
		let mut filter_offsets = Vec::with_capacity(num_offset);
		if num_offset * 4 + FILTER_META_LENGTH > n {
			panic!("invalid filter block data");
		}

		// Calculate the start position of the offsets in the data vector.
		let offsets_offset = n - (num_offset * 4 + FILTER_META_LENGTH);
		// Extract each filter offset from the data.
		for i in 0..num_offset {
			let start = offsets_offset + i * 4;
			let end = offsets_offset + (i + 1) * 4;
			let offset =
				u32::from_le_bytes(data[start..end].try_into().expect("slice length must be 4"));
			filter_offsets.push(offset);
		}

		Self {
			policy,
			data,
			filter_offsets,
			base_lg,
		}
	}

	// Checks if a key may be present in the filter block, given a specific block
	// offset.
	pub(crate) fn may_contain(&self, key: &[u8], block_offset: usize) -> bool {
		// Directly use the provided block offset as the block index.
		let block_index = block_offset >> self.base_lg;

		// Conservatively assume key may be present if block index is beyond known filter offsets.
		if block_index >= self.filter_offsets.len() {
			return true;
		}

		let start = self.filter_offsets[block_index] as usize; // Start of the filter in the data.
		let limit = if block_index + 1 < self.filter_offsets.len() {
			self.filter_offsets[block_index + 1] as usize // End of the filter in the
		                                                  // data.
		} else {
			// Subtract the filter offsets array (4 bytes per offset) + 4 bytes for offsets
			// length + 1 byte for base log
			self.data.len() - (4 * self.filter_offsets.len() + 5)
		};

		// Extract the filter for the given block index.
		let filter = &self.data[start..limit];
		// Use the filter policy to check if the key may be present in the filter.
		self.policy.may_contain(filter, key)
	}
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use test_log::test;

	use super::*;
	use crate::sstable::bloom::LevelDBBloomFilter;
	use crate::{InternalKey, InternalKeyKind};

	       
	                 
                                                                        
                         
                                                                 
                                                                               
                                              
                                                  
  

	       
	                         
                                                                            
                     
                              
                              
                              

                     
                              
                     
                                

                         

                                                                               
                                                
                                                
                                                
                                                  
                                                
                                                     
                                                   
  

	       
	                            
          
                                                                            

                 
                   
                              
                      
                              

                  
                      
                              

                          

                
                      
                              
                                

                         
                                                                               

                                
                                              
                                                 
                                               
                                                 

                                 
                                                 
                                                  
                                                  
                                                    

                                        
                                                  
                                                  
                                                  
                                                    

                               
                                                 
                                                  
                                                  
                                                   
  

	       
	                             
                                                      
                        
                                                                      

                               
                         
                                                                               

                         
                               

                        
                           
                                               
                         
                         
                                        
                                       
                                 
                                       
                         
     

                              
                                           
                                       

                            
                          
   

                            
                                            

                               
                                                                          

                                                          
                    
                                                                                   
   

                                                             
                         
                              
                           
                                                   
                                                              
                     
                                                                                   

                                           

                                                  
                         
    
   

                            
                                                                                  
           
                                                                                                     
          

          
                             
                                                            
    
  

	       
	                              
                                                     
                                                                                   

                   
                              
                              
                              

                         
                                                

                               
                                              
                                              
                                              

                                                                    
                                                   
                                                   
  
}
