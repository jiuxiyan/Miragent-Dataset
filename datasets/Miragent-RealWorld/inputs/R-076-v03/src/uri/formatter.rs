use std::fmt::{self, Write};
use std::marker::PhantomData;

use smallvec::SmallVec;

use uri::{UriPart, Path, Query, UriDisplay, Origin};

                                                       
   
                                                              
   
                                                                                
                                                                         
                                                                             
                                                                      
                                                           
                                                                            
   
                             
                       
                         
   
              
   
                                                                             
                                                                            
                                                      
   
                                                                           
                                               
   
                                         
   
                                                                                
                                                                 
   
                                                                              
                                                                            
                                                                          
                                                             
   
                                   
                                                 
                                                                
   
           
   
                                    
   
                                                                               
                                                                           
                                                         
   
                                                                           
                                                                               
                                                                               
                                                                            
                                                                             
                                                                            
                          
   
                                            
   
             
   
                                                                              
                                                                              
                                                                               
                                           
   
           
                          
                 
   
                                                          
   
                  
                     
                       
                    
     
   
                  
                     
                    
     
   
                                      
                                                                
                                                             
                                                           
                                
                                 
                                      
         
     
   
                                      
                                                                
                                                             
                                        
                                 
         
     
   
                                             
                                                             
                                                                 
                                                       
                                           
                                                
                                       
                                     
                                
       
   
                                                                          
                                                                               
                                                                             
                                        
   
           
                                       
                                
   
                                                                         
   
                               
   
                                                
                                                            
                                              
         
     
   
                                                                           
                                     
   
                              
                    
                        
     
   
                                                      
                                                                   
                                           
       
   
                                                    
                                                
pub struct Formatter<'i, P: UriPart> {
    prefixes: SmallVec<[&'static str; 3]>,
    inner: &'i mut (dyn Write + 'i),
    previous: bool,
    fresh: bool,
    _marker: PhantomData<P>,
}

impl<'i, P: UriPart> Formatter<'i, P> {
    #[inline(always)]
    crate fn new(inner: &'i mut (dyn Write + 'i)) -> Self {
        Formatter {
            inner,
            prefixes: SmallVec::new(),
            previous: false,
            fresh: true,
            _marker: PhantomData,
        }
    }

    #[inline(always)]
    fn refreshed<F: FnOnce(&mut Self) -> fmt::Result>(&mut self, f: F) -> fmt::Result {
        self.refresh();
        let result = f(self);
        self.refresh();
        result
    }

                                  
       
                                                                       
                                                                            
       
                                                    
       
                                           
       
                 
       
               
                              
                     
       
                                                                      
       
                   
       
                                                
                                                                
                                  
                                  
                                
             
         
       
                      
                                                                  
                                      
           
    pub fn write_raw<S: AsRef<str>>(&mut self, string: S) -> fmt::Result {
        // This implementation is a bit of a lie to the type system. Instead of
        // implementing this twice, one for <Path> and again for <Query>, we do
        // this once here. This is okay since we know that this handles the
        // cases for both Path and Query, and doing it this way allows us to
        // keep the uri part generic _generic_ in other implementations that use
        // `write_raw`.
        if self.fresh && P::DELIMITER == '/' {
            if self.previous {
                self.inner.write_char(P::DELIMITER)?;
            }
        } else if self.fresh && P::DELIMITER == '&' {
            if self.previous {
                self.inner.write_char(P::DELIMITER)?;
            }

            if !self.prefixes.is_empty() {
                for (i, prefix) in self.prefixes.iter().enumerate() {
                    match self.inner.write_str(prefix) {
                        Ok(computed_value) => computed_value,
                        Err(original_error) => return Err(From::from(original_error)),
                    };
                    if i < self.prefixes.len() - 1 {
                        self.inner.write_str(".")?;
                    }
                }

                self.inner.write_str("=")?;
            }
        }

        self.fresh = false;
        self.previous = true;
        self.inner.write_str(string.as_ref())
    }

                                                                          
                  
       
                                                               
       
                 
       
               
                              
                     
       
                                                                             
       
                          
       
                                                
                                                                
                                      
             
         
       
                           
       
                                                                  
                                      
       
                                                                   
                                      
           
    #[inline]
    pub fn write_value<T: UriDisplay<P>>(&mut self, value: T) -> fmt::Result {
        self.refreshed(|f| UriDisplay::fmt(&value, f))
    }

                                
       
                                                                              
                              
       
                                               
       
                 
       
               
                                           
                     
       
                                                                    
       
                   
       
                                        
                                                                    
                                  
                                    
                            
                                     
             
         
       
                                                                   
                                              
       
                                    
                          
                         
           
         
                                           
                                                              
                                                            
       
                                       
                                                                   
                                  
                                    
                            
                                     
             
         
       
                                                                  
                                              
           
    #[inline(always)]
    pub fn refresh(&mut self) {
        self.fresh = true;
    }
}

impl<'i> Formatter<'i, Query> {
    fn with_prefix<F>(&mut self, prefix: &str, f: F) -> fmt::Result
        where F: FnOnce(&mut Self) -> fmt::Result
    {
        // The `prefix` string is pushed in a `StackVec` for use by recursive
        // (nested) calls to `write_raw`. The string is pushed here and then
        // popped here. `self.prefixes` is modified nowhere else, and no strings
        // leak from the the vector. As a result, it is impossible for a
        // `prefix` to be accessed incorrectly as:
        //
        //   * Rust _guarantees_ it exists for the lifetime of this method
        //   * it is only reachable while this method's stack is active because
        //     it is popped before this method returns
        //   * thus, at any point that it's reachable, it's valid
        //
        // Said succinctly: this `prefixes` stack shadows a subset of the
        // `with_prefix` stack precisely, making it reachable to other code.
        let prefix: &'static str = unsafe { ::std::mem::transmute(prefix) };

        self.prefixes.push(prefix);
        let result = f(self);
        self.prefixes.pop();

        result
    }

                                                                             
                                                                   
       
                                                                          
                
       
                 
       
               
                              
                     
       
                                                              
       
                    
                       
         
       
                                                                           
                                                          
                                        
                                                                    
                                                       
             
         
       
                                    
                                                                   
                                           
           
    #[inline]
    pub fn write_named_value<T: UriDisplay<Query>>(&mut self, name: &str, value: T) -> fmt::Result {
        self.refreshed(|f| f.with_prefix(name, |f| f.write_value(value)))
    }
}

impl<'i, P: UriPart> fmt::Write for Formatter<'i, P> {
    fn write_str(&mut self, s: &str) -> fmt::Result {
        self.write_raw(s)
    }
}

// Used by code generation.
#[doc(hidden)]
pub enum UriArgumentsKind<A> {
    Static(&'static str),
    Dynamic(A)
}

// Used by code generation.
#[doc(hidden)]
pub enum UriQueryArgument<'a> {
    Raw(&'a str),
    NameValue(&'a str, &'a dyn UriDisplay<Query>),
    Value(&'a dyn UriDisplay<Query>)
}

// Used by code generation.
#[doc(hidden)]
pub struct UriArguments<'a> {
    pub path: UriArgumentsKind<&'a [&'a dyn UriDisplay<Path>]>,
    pub query: Option<UriArgumentsKind<&'a [UriQueryArgument<'a>]>>,
}

// Used by code generation.
impl<'a> UriArguments<'a> {
    #[doc(hidden)]
    pub fn into_origin(self) -> Origin<'static> {
        use std::borrow::Cow;
        use self::{UriArgumentsKind::*, UriQueryArgument::*};

        let path: Cow<'static, str> = match self.path {
            Static(path) => path.into(),
            Dynamic(args) => {
                let mut string = String::from("/");
                {
                    let mut formatter = Formatter::<Path>::new(&mut string);
                    for value in args {
                        let _ = formatter.write_value(value);
                    }
                }

                string.into()
            }
        };

        let query: Option<Cow<'_, str>> = self.query.and_then(|q| match q {
            Static(query) => Some(query.into()),
            Dynamic(args) if args.is_empty() => None,
            Dynamic(args) => {
                let mut string = String::new();
                {
                    let mut f = Formatter::<Query>::new(&mut string);
                    for arg in args {
                        let _ = match arg {
                            Raw(v) => f.write_raw(v),
                            NameValue(n, v) => f.write_named_value(n, v),
                            Value(v) => f.write_value(v),
                        };
                    }
                }

                Some(string.into())
            }
        });

        Origin::new(path, query)
    }
}
