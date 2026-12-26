use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;

use quick_cache::sync::Cache as QCache;
use quick_cache::{Equivalent, Weighter};

use crate::sstable::block::Block;
use crate::Value;

/// Kind constants for differentiating cache entry types
const KIND_DATA: u8 = 0;
const KIND_INDEX: u8 = 1;
const KIND_VLOG: u8 = 2;
const KIND_DATA_HISTORY: u8 = 3;
const KIND_FILTER: u8 = 4;

#[derive(Clone)]
pub(crate) enum Item {
	Data(Arc<Block>),
	Index(Arc<Block>),
	VLog(Value),
	/// Raw bloom-filter partition bytes (not block-encoded)
	Filter(Arc<Value>),
}

/// Hands out the identity under which one instance of a table keeps its blocks in the cache.
///
/// A table id names a file of a manifest, and a restore hands the same ids out again for other
/// files while a reader that began before it still holds, and reads, the tables it had. Blocks
/// keyed by the id of such a table would be served for the table that has its id now. Keyed by
/// instance, they are unreachable for it.
pub(crate) fn next_instance_id() -> u64 {
	static NEXT: AtomicU64 = AtomicU64::new(1);
	NEXT.fetch_add(1, Ordering::Relaxed)
}

/// Cache key with kind-based differentiation.
/// - kind: Differentiates between data blocks, index blocks, and VLog values
/// - id: the table instance (`next_instance_id`) for blocks, the log's generation and the file id
///   for VLog values, see `VLog::cache_id`
/// - offset: Block or value offset within the file
#[derive(Eq, std::hash::Hash, PartialEq)]
pub(crate) struct CacheKey {
	kind: u8,
	id: u64,
	offset: u64,
}

impl From<(u8, u64, u64)> for CacheKey {
	fn from((kind, id, offset): (u8, u64, u64)) -> Self {
		Self {
			kind,
			id,
			offset,
		}
	}
}

impl Equivalent<CacheKey> for (u8, u64, &u64) {
	fn equivalent(&self, key: &CacheKey) -> bool {
		self.0 == key.kind && self.1 == key.id && *self.2 == key.offset
	}
}

#[derive(Clone)]
struct BlockWeighter;

impl Weighter<CacheKey, Item> for BlockWeighter {
	fn weight(&self, _: &CacheKey, item: &Item) -> u64 {
		match item {
			Item::Data(block) => block.size() as u64,
			Item::Index(block) => block.size() as u64,
			Item::VLog(value) => value.len() as u64,
			Item::Filter(bytes) => bytes.len() as u64,
		}
	}
}

pub(crate) struct BlockCache {
	data: QCache<CacheKey, Item, BlockWeighter>,
	// Cache statistics (only enabled in tests)
	            
                      
	            
                        
	            
                       
	            
                         
	            
                      
	            
                        
	            
                              
	            
                                
}

impl BlockCache {
	pub(crate) fn with_capacity_bytes(bytes: u64) -> Self {
		Self {
			data: QCache::with_weighter(10_000, bytes, BlockWeighter),
			            
                                
			            
                                  
			            
                                 
			            
                                   
			            
                                
			            
                                  
			            
                                        
			            
                                          
		}
	}

	/// Drops every entry, which a restore does for the memory: the entries of the tables and the
	/// value-log files that it replaced are not reachable any more (blocks are keyed by table
	/// instance and value-log values by the log's generation, so a reader that is still reading
	/// the old files cannot fill the cache for the restored ones), and would only be evicted.
	pub(crate) fn clear(&self) {
		self.data.clear();
	}

	                                               
	            
	                                      
                      
  

	/// Inserts a data block into the cache.
	pub(crate) fn insert_data_block(&self, table_id: u64, offset: u64, block: Arc<Block>) {
		self.data.insert((KIND_DATA, table_id, offset).into(), Item::Data(block));
	}

	/// Inserts a history data block (with custom comparator) into the cache.
	pub(crate) fn insert_data_block_history(&self, table_id: u64, offset: u64, block: Arc<Block>) {
		self.data.insert((KIND_DATA_HISTORY, table_id, offset).into(), Item::Data(block));
	}

	/// Inserts an index block into the cache.
	pub(crate) fn insert_index_block(&self, table_id: u64, offset: u64, block: Arc<Block>) {
		self.data.insert((KIND_INDEX, table_id, offset).into(), Item::Index(block));
	}

	/// Inserts a VLog value into the cache.
	pub(crate) fn insert_vlog(&self, id: u64, offset: u64, value: Value) {
		self.data.insert((KIND_VLOG, id, offset).into(), Item::VLog(value));
	}

	/// Inserts a bloom-filter partition (raw bytes) into the cache.
	pub(crate) fn insert_filter_partition(&self, table_id: u64, offset: u64, bytes: Arc<Value>) {
		self.data.insert((KIND_FILTER, table_id, offset).into(), Item::Filter(bytes));
	}

	/// Retrieves a bloom-filter partition from the cache.
	pub(crate) fn get_filter_partition(&self, table_id: u64, offset: u64) -> Option<Arc<Value>> {
		let key = (KIND_FILTER, table_id, &offset);
		match self.data.get(&key) {
			Some(Item::Filter(bytes)) => Some(bytes),
			_ => None,
		}
	}

	/// Retrieves a data block from the cache.
	pub(crate) fn get_data_block(&self, table_id: u64, offset: u64) -> Option<Arc<Block>> {
		let key = (KIND_DATA, table_id, &offset);
		let item = self.data.get(&key);

		            
   
                      
                                                                      
           
                                                                        
    
   

		match item.as_ref()? {
			Item::Data(block) => Some(Arc::clone(block)),
			_ => None,
		}
	}

	/// Retrieves a history data block from the cache.
	pub(crate) fn get_data_block_history(&self, table_id: u64, offset: u64) -> Option<Arc<Block>> {
		let key = (KIND_DATA_HISTORY, table_id, &offset);
		let item = self.data.get(&key);

		            
   
                      
                                                                              
           
                                                                                
    
   

		match item.as_ref()? {
			Item::Data(block) => Some(Arc::clone(block)),
			_ => None,
		}
	}

	/// Retrieves an index block from the cache.
	pub(crate) fn get_index_block(&self, table_id: u64, offset: u64) -> Option<Arc<Block>> {
		let key = (KIND_INDEX, table_id, &offset);
		let item = self.data.get(&key);

		            
   
                      
                                                                       
           
                                                                         
    
   

		match item.as_ref()? {
			Item::Index(block) => Some(Arc::clone(block)),
			_ => None,
		}
	}

	/// Retrieves a VLog value from the cache.
	pub(crate) fn get_vlog(&self, id: u64, offset: u64) -> Option<Value> {
		let key = (KIND_VLOG, id, &offset);
		let item = self.data.get(&key);

		            
   
                      
                                                                      
           
                                                                        
    
   

		match item.as_ref()? {
			Item::VLog(value) => Some(value.clone()),
			_ => None,
		}
	}

	            
	                        
	                                              
              
                                                                        
                                                                            
                                                                          
                                                                              
                                                                        
                                                                            
                                                                                        
                            
                        
                                                
   
  

	            
	                          
	                                  
                                                                
                                                                  
                                                                 
                                                                   
                                                                
                                                                  
                                                                        
                                                                          
  
}

                                              
            
                             
                              
                    
                      
                     
                       
                    
                      
                            
                              
 

            
                 
                                  
                                                                            
  

                                    
                                                                                    
  

                                      
                                         
  

                                 
                                    
                 
      
          
                                          
   
  
 
