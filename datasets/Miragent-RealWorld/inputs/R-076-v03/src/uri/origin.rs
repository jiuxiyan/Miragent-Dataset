use std::fmt::{self, Display};
use std::borrow::Cow;

use ext::IntoOwned;
use parse::{Indexed, IndexedStr};
use uri::{as_utf8_unchecked, Error, Segments};

use state::Storage;

                                                                  
   
                                                                               
                                                                            
                   
   
               
   
                                                                               
   
           
                                                      
                                                      
                                                 
       
   
                                                                               
                                                         
   
                   
   
                                                                               
                                                                          
                                               
   
                                                                     
   
           
                          
                                    
                        
        
             
               
                   
        
                              
                                                             
       
       
   
                                                             
   
           
                          
                                    
                     
                                            
                                                 
                                             
        
                           
                                                              
       
       
   
                                                                               
                                   
   
           
                          
                                    
                     
                        
                                
       
   
                          
                              
        
                                       
                                                            
                                                                                  
                                                         
       
       
#[derive(Clone, Debug)]
pub struct Origin<'a> {
    crate source: Option<Cow<'a, str>>,
    crate path: IndexedStr<'a>,
    crate query: Option<IndexedStr<'a>>,
    crate segment_count: Storage<usize>,
}

impl<'a, 'b> PartialEq<Origin<'b>> for Origin<'a> {
    fn eq(&self, other: &Origin<'b>) -> bool {
        self.path() == other.path() && self.query() == other.query()
    }
}

impl<'a> IntoOwned for Origin<'a> {
    type Owned = Origin<'static>;

    fn into_owned(self) -> Origin<'static> {
        Origin {
            source: self.source.into_owned(),
            path: self.path.into_owned(),
            query: self.query.into_owned(),
            segment_count: self.segment_count
        }
    }
}

impl<'a> Origin<'a> {
    #[inline]
    crate unsafe fn raw(
        source: Cow<'a, [u8]>,
        path: Indexed<'a, [u8]>,
        query: Option<Indexed<'a, [u8]>>
    ) -> Origin<'a> {
        Origin {
            source: Some(as_utf8_unchecked(source)),
            path: path.coerce(),
            query: query.map(|q| q.coerce()),
            segment_count: Storage::new()
        }
    }

    // Used mostly for testing and to construct known good URIs from other parts
    // of Rocket. This should _really_ not be used outside of Rocket because the
    // resulting `Origin's` are not guaranteed to be valid origin URIs!
    #[doc(hidden)]
    pub fn new<P, Q>(path: P, query: Option<Q>) -> Origin<'a>
        where P: Into<Cow<'a, str>>, Q: Into<Cow<'a, str>>
    {
        Origin {
            source: None,
            path: Indexed::from(path),
            query: query.map(Indexed::from),
            segment_count: Storage::new()
        }
    }

    // Used to fabricate URIs in several places. Equivalent to `Origin::new("/",
    // None)` or `Origin::parse("/").unwrap()`. Should not be used outside of
    // Rocket, though doing so would be less harmful.
    #[doc(hidden)]
    pub fn dummy() -> Origin<'static> {
        Origin::new::<&'static str, &'static str>("/", None)
    }

                                                                       
                                                                           
       
                 
       
               
                              
                                      
       
                                    
                                                                    
                                         
                                               
       
                                      
                                                           
           
    pub fn parse(string: &'a str) -> Result<Origin<'a>, Error<'a>> {
        ::parse::uri::origin_from_str(string)
    }

    // Parses an `Origin` that may contain `<` or `>` characters which are
    // invalid according to the RFC but used by Rocket's routing URIs Don't use
    // this outside of Rocket!
    #[doc(hidden)]
    pub fn parse_route(string: &'a str) -> Result<Origin<'a>, Error<'a>> {
        ::parse::uri::route_origin_from_str(string)
    }

                                                                       
                                                       
                                                                                
                                                                             
       
                 
       
               
                              
                                      
       
                                                 
                                                                  
                                               
                                      
           
    pub fn parse_owned(string: String) -> Result<Origin<'static>, Error<'static>> {
        // We create a copy of a pointer to `string` to escape the borrow
        // checker. This is so that we can "move out of the borrow" later.
        //
        // For this to be correct and safe, we need to ensure that:
        //
        //  1. No `&mut` references to `string` are created after this line.
        //  2. `string` isn't dropped by `copy_of_str` is live.
        //
        // These two facts can be easily verified. An `&mut` can be created
        // because `string` isn't `mut`. Then, `string` is clearly not dropped
        // since it's passed in to `source`.
        let copy_of_str = unsafe { &*(string.as_str() as *const str) };
        let origin = Origin::parse(copy_of_str)?;

        let uri = match origin {
            Origin { source: Some(_), path, query, segment_count } => Origin {
                segment_count,
                path: path.into_owned(),
                query: query.into_owned(),
                // At this point, it's impossible for anything to be borrowing
                // `string` except for `source`, even though Rust doesn't know
                // it. Because we're replacing `source` here, there can't
                // possibly be a borrow remaining, it's safe to "move out of the
                // borrow".
                source: Some(Cow::Owned(string)),
            },
            _ => unreachable!("parser always parses with a source")
        };

        Ok(uri)
    }

                                                                           
       
                                                                           
                                                 
       
                 
       
               
                              
                                      
       
                                                 
                                        
       
                                                      
                                        
       
                                                           
                                           
           
    pub fn is_normalized(&self) -> bool {
        self.path().starts_with('/') &&
            !self.path().contains("//") &&
            !(self.path().len() > 1 && self.path().ends_with('/'))
    }

                          
       
                                                                           
                                                 
       
                 
       
               
                              
                                      
       
                                                           
                                           
       
                                                  
                                            
                                                                   
           
    pub fn to_normalized(&self) -> Origin {
        if self.is_normalized() {
            Origin::new(self.path(), self.query())
        } else {
            let mut new_path = String::with_capacity(self.path().len());
            for segment in self.segments() {
                use std::fmt::Write;
                let _ = write!(new_path, "/{}", segment);
            }

            if new_path.is_empty() {
                new_path.push('/');
            }

            Origin::new(new_path, self.query())
        }
    }

                                          
       
                    
       
                               
       
               
                              
                                      
       
                                                   
                                         
           
       
                           
       
               
                              
                                      
       
                                                            
                                         
           
    #[inline]
    pub fn path(&self) -> &str {
        self.path.from_cow_source(&self.source)
    }

                                                                         
                                                                             
                                                                          
                   
       
                    
       
                                                    
       
               
                              
                                      
       
                                                       
                                                             
                                                                                 
       
                                                        
                                                              
                                                                                 
           
    #[inline]
    pub fn map_path<F: FnOnce(&str) -> String>(&self, f: F) -> Option<Self> {
        let path = f(self.path());
        if !path.starts_with('/') || !path.bytes().all(crate::parse::uri::is_pchar) {
            return None;
        }

        Some(Origin {
            source: self.source.clone(),
            path: path.into(),
            query: self.query.clone(),
            segment_count: Storage::new(),
        })
    }

                                                                                 
            
       
                    
       
                                
       
               
                              
                                      
       
                                                                 
                                                       
           
       
                                     
       
               
                              
                                      
       
                                                   
                                      
           
    #[inline]
    pub fn query(&self) -> Option<&str> {
        self.query.as_ref().map(|q| q.from_cow_source(&self.source))
    }

                                                            
       
                 
       
               
                              
                                      
       
                                                                  
                                                    
       
                          
                                      
           
    pub fn clear_query(&mut self) {
        self.query = None;
    }

                                                                            
                       
       
                    
       
                                                 
       
               
                              
                                      
       
                                                          
                                                        
                     
                                              
                                              
                                              
                                                        
             
         
           
       
                                  
       
               
                              
                                      
       
                                                                         
                                                        
                     
                                              
                                              
                                              
                                              
                                                       
             
         
           
    #[inline(always)]
    pub fn segments(&self) -> Segments {
        Segments(self.path())
    }

                                                                            
                                                       
       
                                                                            
                                                                          
       
                    
       
                                                 
       
               
                              
                                      
       
                                                   
                                           
           
       
                                  
       
               
                              
                                      
       
                                                          
                                           
           
    #[inline]
    pub fn segment_count(&self) -> usize {
        *self.segment_count.get_or_set(|| self.segments().count())
    }
}

impl<'a> Display for Origin<'a> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "{}", self.path())?;
        if let Some(q) = self.query() {
            write!(f, "?{}", q)?;
        }

        Ok(())
    }
}

            
           
                      

                                                       
                                                                  
                               
                                                                                
                                                                                 
                                                  
                                                                                     
                                                
             
         

                          
     

                                                           
                                             
                           
                                                               
          

                                                         
                          
     

           
                        
                                       
                           
     

           
                               
                                   
                                    
                                     
                                     
                                      
                                       
                                       
                                      
     

           
                        
                                      
                                       
                                         
                                            
                                                           
                                                
                                                
                                                 
                                                     
                                                           
                                      
     

           
                                
                                       
                                           
                                            
                                              
                                                    
                                                  
                                            
                                               
                                                
                                                  
                                                        
                                                      
                                                
     

           
                               
                                                         
                                                  
                                                    
                                                                
                                                                    
                                                          
                                                           
                                                              
                                                          
                                                                      
     

           
                                           
                                                               
     

           
                           
                                           
                                         
                                              
                                                   
                                                     
                                            
     

                                                   
                                              
                                       
     

           
                               
                                  
                                       
                                  
                                   
                                   
                              
     

           
                       
                                             
                                              
                                                       
                                         
                                   
                                   
                                       
     

           
                     
                                                
                     
                            
                         

                                                        
                                                         
                                                                
                                                             
                                                           
                                                                    
                                                                           
     
 
