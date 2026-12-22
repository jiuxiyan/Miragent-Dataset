                                                           

mod uri;
mod uri_display;
mod formatter;
mod from_uri_param;
mod origin;
mod authority;
mod absolute;
mod segments;

crate mod encoding;

pub use parse::uri::Error;

pub use self::uri::*;
pub use self::authority::*;
pub use self::origin::*;
pub use self::absolute::*;
pub use self::uri_display::*;
pub use self::formatter::*;
pub use self::from_uri_param::*;
pub use self::segments::*;

mod private {
    pub trait Sealed {}
    impl Sealed for super::Path {}
    impl Sealed for super::Query {}
}

                                                     
   
                                                                             
                                                                            
                                                                     
               
   
                                                                       
   
           
   
                                                                          
                                                                                
                                                                                
                                                                            
                                                                             
                                                                               
                                                                            
          
   
                         
                       
                                   
                                 
pub trait UriPart: private::Sealed {
    const DELIMITER: char;
}

                                                                           
   
                                                                               
                                         
   
           
                                        
                                   
       
   
                             
#[derive(Debug, Clone, Copy)]
pub enum Path {  }

                                                                            
   
                                                                           
   
           
                                                 
                                                    
       
   
                             
#[derive(Debug, Clone, Copy)]
pub enum Query {  }

impl UriPart for Path {
    const DELIMITER: char = '/';
}

impl UriPart for Query {
    const DELIMITER: char = '&';
}
