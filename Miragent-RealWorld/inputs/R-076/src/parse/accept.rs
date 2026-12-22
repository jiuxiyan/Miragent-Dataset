use pear::parser;
use pear::parsers::*;

use {Accept, QMediaType};
use parse::checkers::is_whitespace;
use parse::media_type::media_type;

type Input<'a> = ::parse::IndexedInput<'a, str>;
type Result<'a, T> = ::pear::Result<T, Input<'a>>;

#[parser]
fn weighted_media_type<'a>(input: &mut Input<'a>) -> Result<'a, QMediaType> {
    let media_type = media_type()?;
    let weight = match media_type.params().next() {
        Some(("q", value)) if value.len() <= 5 => match value.parse::<f32>().ok() {
            Some(q) if q > 1. => return Err(pear_error!("q value must be <= 1")),
            Some(q) if q < 0. => return Err(pear_error!("q value must be > 0")),
            Some(q) => Some(q),
            None => return Err(pear_error!("invalid media-type weight"))
        },
        _ => None
    };

    QMediaType(media_type, weight)
}

#[parser]
fn accept<'a>(input: &mut Input<'a>) -> Result<'a, Accept> {
    Accept(series(false, ',', is_whitespace, weighted_media_type)?)
}

pub fn parse_accept(input: &str) -> Result<Accept> {
    parse!(accept: &mut input.into())
}

            
          
                  
                            

                               
                            
                                         
                                     
                                                                        
             
           
     

                                  
                                             
                                          
                                                
                                                       
                                                           
             
           
     

           
                           
                                   
                                                                          
                                  
                                
                                     
                                              
                                                     
                                                                                   
                                                                   
                                                                          
                                                    
     

           
                         
                                                         
                                                       
                                                             
                                                                           
                                                             
                                                                         
                                                                              
     
 
