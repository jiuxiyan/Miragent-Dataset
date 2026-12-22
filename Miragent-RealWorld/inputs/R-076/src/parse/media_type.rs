use std::borrow::Cow;

use pear::{parser, switch};
use pear::parsers::*;

use media_type::{MediaType, Source};
use parse::checkers::{is_whitespace, is_valid_token};
use parse::IndexedStr;

type Input<'a> = ::parse::IndexedInput<'a, str>;
type Result<'a, T> = ::pear::Result<T, Input<'a>>;

#[parser]
fn quoted_string<'a>(input: &mut Input<'a>) -> Result<'a, IndexedStr<'a>> {
    eat('"')?;

    let mut is_escaped = false;
    let inner = take_while(|c| {
        if is_escaped { is_escaped = false; return true; }
        if c == '\\' { is_escaped = true; return true; }
        c != '"'
    })?;

    eat('"')?;
    inner
}

#[parser]
fn media_param<'a>(input: &mut Input<'a>) -> Result<'a, (IndexedStr<'a>, IndexedStr<'a>)> {
    let key = (take_some_while_until(is_valid_token, '=')?, eat('=')?).0;
    let value = switch! {
        peek('"') => quoted_string()?,
        _ => take_some_while_until(is_valid_token, ';')?
    };

    (key, value)
}

#[parser]
pub fn media_type<'a>(input: &mut Input<'a>) -> Result<'a, MediaType> {
    let (top, sub, params) = {
        let top = (take_some_while_until(is_valid_token, '/')?, eat('/')?).0;
        let sub = take_some_while_until(is_valid_token, ';')?;
        let params = series(true, ';', is_whitespace, |i| {
            media_param(i).map(|(k, v)| (k.coerce_lifetime(), v.coerce_lifetime()))
        })?;

        (top.coerce_lifetime(), sub.coerce_lifetime(), params)
    };

    MediaType {
        source: Source::Custom(Cow::Owned(input.source().to_string())),
        top, sub, params
    }
}

pub fn parse_media_type(input: &str) -> Result<MediaType> {
    parse!(media_type: &mut input.into())
}

            
          
                  
                                

                                  
                            
                                                                        
                               
                                                            
             
           
     

                               
                            
                                             
                                             
                                                                        
             
           
     

                                  
                                                                         
                                                
                                        

                                                                         
                                          
                                                                           
                                                                             
                                                               
                                          
                                          
                 
             
           

                                                
                                                            
                                                                                     
                                                                             
     

           
                           
                                   
                             
                             
     

           
                         
                                                                   
                                                                                  
                                                                   

                                                                      
                                                            
                                                                        
                                                                          
                                                                      

                                                                            
                          
                                           
                                                    
          
     

           
                         
                          
                                             
                                                 
                                                      
          

                          
                                                    
                                                 
                                                                  
          

                          
                                             
                                                 
                                        
          

                          
                                           
                                                     
                                  
          

                          
                                      
                                 
                                                        
          

                          
                                                                                         
                                      
                                                                          
          

                          
                                                           
                                 
                                                       
          

                          
                                                 
                                  
                                
          

                          
                                                      
                                  
                                            
          

                          
                                                        
                                  
                                              
          

                          
                                                        
                                 
                                                                              
          
     

           
                                
                                       
                                                                              
                                       
                                                                 
                                             
                                                          
     

           
                          
                                     
                                  
                                  
                                   
                              
                               
                               
                                
                                              
                                               
                                 
                                       
                                       
                                       
                                      
                                       
                                      
                                      
                                         
                                              
                                              
                                            
                                  
                                   
                                  
                                   
     
 
