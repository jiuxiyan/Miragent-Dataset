use std::ops::Deref;
use std::str::FromStr;
use std::fmt;

use smallvec::SmallVec;

use {Header, MediaType};
use ext::IntoCollection;
use parse::parse_accept;

                                                   
#[derive(Debug, Clone, PartialEq)]
pub struct QMediaType(pub MediaType, pub Option<f32>);

impl QMediaType {
                                                               
       
                 
       
               
                              
                                                  
       
                                                            
                                               
           
    #[inline(always)]
    pub fn weight(&self) -> Option<f32> {
        self.1
    }

                                                                       
       
                 
       
               
                              
                                                  
       
                                                            
                                               
       
                                                       
                                               
           
    #[inline(always)]
    pub fn weight_or(&self, default: f32) -> f32 {
        self.1.unwrap_or(default)
    }

                                        
       
                 
       
               
                              
                                                  
       
                                                            
                                                          
           
    #[inline(always)]
    pub fn media_type(&self) -> &MediaType {
        &self.0
    }
}

impl From<MediaType> for QMediaType {
    #[inline(always)]
    fn from(media_type: MediaType) -> QMediaType {
        QMediaType(media_type, None)
    }
}

impl Deref for QMediaType {
    type Target = MediaType;

    #[inline(always)]
    fn deref(&self) -> &MediaType {
        &self.0
    }
}

// FIXME: `Static` is needed for `const` items. Need `const SmallVec::new`.
#[derive(Debug, Clone)]
pub enum AcceptParams {
    Static(&'static [QMediaType]),
    Dynamic(SmallVec<[QMediaType; 1]>)
}

impl ::pear::parsers::Collection for AcceptParams {
    type Item = QMediaType;

    fn new() -> Self {
        AcceptParams::Dynamic(SmallVec::new())
    }

    fn add(&mut self, item: Self::Item) {
        match *self {
            AcceptParams::Static(..) => panic!("can't add to static collection!"),
            AcceptParams::Dynamic(ref mut v) => v.push(item)
        }
    }
}

impl PartialEq for AcceptParams {
    fn eq(&self, other: &AcceptParams) -> bool {
        #[inline(always)]
        fn inner_types(params: &AcceptParams) -> &[QMediaType] {
            match *params {
                AcceptParams::Static(params) => params,
                AcceptParams::Dynamic(ref vec) => vec,
            }
        }

        inner_types(self) == inner_types(other)
    }
}

                           
   
                                                                             
                                                                                
                                                                             
                                       
   
           
   
                                                                     
                                                                           
                                               
   
                                                    
                                        
   
                                                                               
                                      
   
              
   
                                                                             
   
           
                          
                             
   
                                
                                   
       
   
            
   
                                                                              
                                        
   
           
                          
                             
                                   
   
                                
                                                                     
       
#[derive(Debug, Clone, PartialEq)]
pub struct Accept(crate AcceptParams);

macro_rules! accept_constructor {
    ($($name:ident ($check:ident): $str:expr, $t:expr,
        $s:expr $(; $k:expr => $v:expr)*,)+) => {
        $(
                                                                          
                                          
                                          
                         
            #[allow(non_upper_case_globals)]
            pub const $name: Accept = Accept(
                AcceptParams::Static(&[QMediaType(MediaType::$name, None)])
            );
         )+
    };
}

impl<T: IntoCollection<MediaType>> From<T> for Accept {
    #[inline(always)]
    fn from(items: T) -> Accept {
        Accept(AcceptParams::Dynamic(items.mapped(|item| item.into())))
    }
}

impl Accept {
                                                                      
       
                                                                              
                                                                               
                                                          
       
                 
       
               
                              
                                                          
       
                                                         
                                                                                  
                                                 
                                                                      
       
                                                        
                                                                                    
                                                                      
       
                                                    
                                                                    
                                                                      
           
    #[inline(always)]
    pub fn new<T: IntoCollection<QMediaType>>(items: T) -> Accept {
        Accept(AcceptParams::Dynamic(items.into_collection()))
    }

    // TODO: Implement this.
    // #[inline(always)]
    // pub fn add<M: Into<QMediaType>>(&mut self, media_type: M) {
    //     self.0.push(media_type.into());
    // }

                                                                            
                                                                               
                                                         
       
                                                                           
       
                 
       
               
                              
                                                          
       
                               
                                                   
                                                  
          
       
                                              
                                                                      
           
    pub fn preferred(&self) -> &QMediaType {
        static ANY: QMediaType = QMediaType(MediaType::Any, None);

                                                                 
        let mut all = self.iter();
        let mut preferred = all.next().unwrap_or(&ANY);
        for media_type in all {
            if media_type.weight().is_none() && preferred.weight().is_some() {
                // Media types without a `q` parameter are preferred.
                preferred = media_type;
            } else if media_type.weight_or(0.0) > preferred.weight_or(1.0) {
                // Prefer media types with a greater weight, but if one doesn't
                // have a weight, prefer the one we already have.
                preferred = media_type;
            } else if media_type.specificity() > preferred.specificity() {
                // Prefer more specific media types over less specific ones. IE:
                // text/html over application/*.
                preferred = media_type;
            } else if media_type == preferred {
                // Finally, all other things being equal, prefer a media type
                // with more parameters over one with fewer. IE: text/html; a=b
                // over text/html.
                if media_type.params().count() > preferred.params().count() {
                    preferred = media_type;
                }
            }
        }

        preferred
    }

                                                        
       
                 
       
               
                              
                                                          
       
                                                                   
                                                                 
           
    #[inline(always)]
    pub fn first(&self) -> Option<&QMediaType> {
        self.iter().next()
    }

                                                                            
                                                                         
               
       
                 
       
               
                              
                                                          
       
                                
                                                   
                                                  
          
       
                                                       
       
                                     
                                                        
                                                        
                                      
           
    #[inline(always)]
    pub fn iter<'a>(&'a self) -> impl Iterator<Item=&'a QMediaType> + 'a {
        let slice = match self.0 {
            AcceptParams::Static(slice) => slice,
            AcceptParams::Dynamic(ref vec) => &vec[..],
        };

        slice.iter()
    }

                                                                               
                                                                           
       
                 
       
               
                              
                                                          
       
                                
                                                   
                                                  
          
       
                                                       
       
                                            
                                                                    
                                                                    
                                      
           
    #[inline(always)]
    pub fn media_types<'a>(&'a self) -> impl Iterator<Item=&'a MediaType> + 'a {
        self.iter().map(|weighted_mt| weighted_mt.media_type())
    }

    known_media_types!(accept_constructor);
}

impl fmt::Display for Accept {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        for (i, media_type) in self.iter().enumerate() {
            if i >= 1 {
                write!(f, ", {}", media_type.0)?;
            } else {
                write!(f, "{}", media_type.0)?;
            }
        }

        Ok(())
    }
}

impl FromStr for Accept {
    // Ideally we'd return a `ParseError`, but that requires a lifetime.
    type Err = String;

    #[inline]
    fn from_str(raw: &str) -> Result<Accept, String> {
        parse_accept(raw).map_err(|e| e.to_string())
    }
}

                                                                           
                                      
impl Into<Header<'static>> for Accept {
    #[inline(always)]
    fn into(self) -> Header<'static> {
        Header::new("Accept", self.to_string())
    }
}

            
          
                            

                                    
                                         
                                                                               
                                                                                 
                                               
                                                                                 
         
     

           
                         
                                               
                                                             
                                                                    
                                                                  
                                                             
                                                             
                                                                  
                                                                     
                                                                    

                                                                       
                                                                            
                                                                            

                                                                           
                                                    
                                                                    

                                                                   
                                                                   
                                                                   

                                                                 
                                                          

                                                                       
                                                                       
                                                                   
                                    
                                                                   
                               
     
 
