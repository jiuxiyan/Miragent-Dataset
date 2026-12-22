                                                                          
                                      

                                                                            
                                                                       
                                                                      
   
           
                            
                                   
   
                                                               
                                      
   
                         
                        
               
                             
              
     
   
                         
                        
               
                             
              
     
   
                         
                      
                         
                         
     
   
                                               
               
                      
                                                
                      
                                                 
   
                                            
                                                
   
                                                              
                                                                       
                                                                       
                                                                     
   
                                                                     
                    
                                                                       
                                                                       
                                                                     
   
                                                                      
                                                                       
                                                                       
                                                                     
       

use std::any::TypeId;
use std::collections::hash_map::HashMap;
use std::fmt::Debug;
use std::sync::Arc;

const BASE_VERSION: u16 = 1;

                                                                                
pub trait VersionFilter: Debug {
                                                        
    fn is_supported(&self, version: u16) -> bool;
}

impl VersionFilter for () {
    fn is_supported(&self, _version: u16) -> bool {
        true
    }
}
   
                                                                            
                                                   
#[derive(Clone, Debug)]
pub struct VersionMap {
    versions: Vec<HashMap<TypeId, u16>>,
    filter: Arc<dyn VersionFilter + Send + Sync>,
}

impl Default for VersionMap {
    fn default() -> Self {
        VersionMap {
            versions: vec![HashMap::new(); 1],
            filter: Arc::new(()),
        }
    }
}

impl VersionMap {
                                                          
    pub fn new() -> Self {
        Default::default()
    }

                                                               
    pub fn with_filter(filter: Arc<dyn VersionFilter + Send + Sync>) -> Self {
        VersionMap {
            versions: vec![HashMap::new(); 1],
            filter,
        }
    }

                                                             
    pub fn new_version(&mut self) -> &mut Self {
        self.versions.push(HashMap::new());
        self
    }

                                                                                     
    pub fn set_type_version(&mut self, type_id: TypeId, type_version: u16) -> &mut Self {
                                                                                    
        self.versions
            .last_mut()
            .unwrap()
            .insert(type_id, type_version);
        self
    }

                                                                                       
                                                                                             
    pub fn get_type_version(&self, root_version: u16, type_id: TypeId) -> u16 {
        let version_space = if root_version > self.latest_version() || root_version == 0 {
            self.versions.as_slice()
        } else {
            self.versions.split_at(root_version as usize).0
        };

        for i in (0..version_space.len()).rev() {
            if let Some(version) = version_space[i].get(&type_id) {
                return *version;
            }
        }

        BASE_VERSION
    }

                                   
    pub fn latest_version(&self) -> u16 {
        self.versions.len() as u16
    }

                                                                    
    pub fn is_supported(&self, version: u16) -> bool {
        if version == 0 || version > self.latest_version() {
            false
        } else {
            self.filter.is_supported(version)
        }
    }
}

            
           
                                                  
                       
                                   

                      
                            
                           

                    
                    

                                     
                                                      
                       
         
     

           
                               
                                   
                                           
     

           
                            
                                       
                                       
                                           
     

           
                             
                                       
                                                       
                                                             
                                                            

                                                                      
                                                                            
                                                                           
     

           
                                    
                                       

                          
                                                          
                                                                      
                                                                     
                               
         

                          
                                                                          
                                                                                    
                                                                                   
         
     

           
                                            
                                                

                                         
     

           
                                     
                                                
                                                             
                                                           

                                       
                                           
                                                  
                                                 
                         
                                           
                         
                                                 
                         
                                                  

                                                          
                                                                 
                                                                

                                                          
                                                                 
                                                                

                                                          
                                                                 
                                                                

                                                          
                                                                 
                                                                
     

           
                          
                                   
                                                                                 
     

           
                                    
                                       
                                                                     

                                                                      

                                           
                                                                        
                                                                                 
     

           
                              
                                           
                         

                                     
                                    
                                    
                                     

                                                                 
                         
                         
                         
                         
                         

                             
                                      
                                     
                                     
                                     
                                     
                                      
                                      
                                           
     
 
