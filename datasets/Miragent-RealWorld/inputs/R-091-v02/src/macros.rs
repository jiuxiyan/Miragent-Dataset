                                                                                                            
                                                      
   
                  
                          
     
                       
                    
                        
                    
                         
                        
                      
             
         
       
       
   
                                                                                
                                                                             
                                                                         
                                                                      
                                                                             
                                                           
   
                  
                          
     
                   
                                         
   
                       
                     
                               
                    
                                    
         
       
       
   
                                                               
   
                  
                          
     
                       
                 
              
                   
                    
       
       
   
                                                                        
                  
                                                       
     
                                         
                    
                        
                    
                         
                        
                      
             
         
       
   
                                               
                    
                        
                    
                         
                        
                      
             
         
              
        
#[macro_export(local_inner_macros)]
macro_rules! json {
                                                                          
    ($($json:tt)+) => {
        json_internal!($($json)+)
    };
}

                                                                               
                                                                             
                                                                                
                                                               
  
                                                                            
                                                                  
#[macro_export(local_inner_macros)]
              
macro_rules! json_internal {
                                                                              
                                                                                
                       
      
                                                            
                                                                              

                                
    (@array [$($elems:expr,)*]) => {
        json_internal_vec![$($elems,)*]
    };

                                   
    (@array [$($elems:expr),*]) => {
        json_internal_vec![$($elems),*]
    };

                              
    (@array [$($elems:expr,)*] null $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!(null)] $($rest)*)
    };

                              
    (@array [$($elems:expr,)*] true $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!(true)] $($rest)*)
    };

                               
    (@array [$($elems:expr,)*] false $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!(false)] $($rest)*)
    };

                                
    (@array [$($elems:expr,)*] [$($array:tt)*] $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!([$($array)*])] $($rest)*)
    };

                             
    (@array [$($elems:expr,)*] {$($map:tt)*} $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!({$($map)*})] $($rest)*)
    };

                                                       
    (@array [$($elems:expr,)*] $next:expr, $($rest:tt)*) => {
        json_internal!(@array [$($elems,)* json_internal!($next),] $($rest)*)
    };

                                                            
    (@array [$($elems:expr,)*] $last:expr) => {
        json_internal!(@array [$($elems,)* json_internal!($last)])
    };

                                           
    (@array [$($elems:expr),*] , $($rest:tt)*) => {
        json_internal!(@array [$($elems,)*] $($rest)*)
    };

                                                  
    (@array [$($elems:expr),*] $unexpected:tt $($rest:tt)*) => {
        json_unexpected!($unexpected)
    };

                                                                              
                                                                          
                                            
      
                                                                              
      
                                                                            
                                                 
                                                                              

            
    (@object $object:ident () () ()) => {};

                                                           
    (@object $object:ident [$($key:tt)+] ($value:expr) , $($rest:tt)*) => {
        let _ = $object.insert(($($key)+).into(), $value);
        json_internal!(@object $object () ($($rest)*) ($($rest)*));
    };

                                                  
    (@object $object:ident [$($key:tt)+] ($value:expr) $unexpected:tt $($rest:tt)*) => {
        json_unexpected!($unexpected);
    };

                                                    
    (@object $object:ident [$($key:tt)+] ($value:expr)) => {
        let _ = $object.insert(($($key)+).into(), $value);
    };

                            
    (@object $object:ident ($($key:tt)+) (: null $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!(null)) $($rest)*);
    };

                            
    (@object $object:ident ($($key:tt)+) (: true $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!(true)) $($rest)*);
    };

                             
    (@object $object:ident ($($key:tt)+) (: false $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!(false)) $($rest)*);
    };

                              
    (@object $object:ident ($($key:tt)+) (: [$($array:tt)*] $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!([$($array)*])) $($rest)*);
    };

                           
    (@object $object:ident ($($key:tt)+) (: {$($map:tt)*} $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!({$($map)*})) $($rest)*);
    };

                                                     
    (@object $object:ident ($($key:tt)+) (: $value:expr , $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!($value)) , $($rest)*);
    };

                                                          
    (@object $object:ident ($($key:tt)+) (: $value:expr) $copy:tt) => {
        json_internal!(@object $object [$($key)+] (json_internal!($value)));
    };

                                                                        
    (@object $object:ident ($($key:tt)+) (:) $copy:tt) => {
                                               
        json_internal!();
    };

                                                                         
               
    (@object $object:ident ($($key:tt)+) () $copy:tt) => {
                                               
        json_internal!();
    };

                                                           
    (@object $object:ident () (: $($rest:tt)*) ($colon:tt $($copy:tt)*)) => {
                                                                   
        json_unexpected!($colon);
    };

                                                                      
    (@object $object:ident ($($key:tt)*) (, $($rest:tt)*) ($comma:tt $($copy:tt)*)) => {
                                                                   
        json_unexpected!($comma);
    };

                                                                         
                                                                    
    (@object $object:ident () (($key:expr) : $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object ($key) (: $($rest)*) (: $($rest)*));
    };

                                          
    (@object $object:ident ($($key:tt)*) ($tt:tt $($rest:tt)*) $copy:tt) => {
        json_internal!(@object $object ($($key)* $tt) ($($rest)*) ($($rest)*));
    };

                                                                              
                               
      
                                                    
                                                                              

    (null) => {
        $crate::value::owned::Value::Null
    };

    (true) => {
        $crate::value::owned::Value::Bool(true)
    };

    (false) => {
        $crate::value::owned::Value::Bool(false)
    };

    ([]) => {
        $crate::value::owned::Value::Array(json_internal_vec![])
    };

    ([ $($tt:tt)+ ]) => {
        $crate::value::owned::Value::Array(json_internal!(@array [] $($tt)+))
    };

    ({}) => {
        $crate::value::owned::Value::Object($crate::value::owned::Map::new())
    };

    ({ $($tt:tt)+ }) => {
        $crate::value::owned::Value::Object({
            let mut object = $crate::value::owned::Map::new();
            json_internal!(@object object () ($($tt)+) ($($tt)+));
            object
        })
    };

                                                                            
                                      
    ($other:expr) => {
        $crate::serde::to_owned_value(&$other).unwrap()
    };
}

                                                                           
                                                                           
                                                         
#[macro_export]
              
macro_rules! json_internal_vec {
    ($($content:tt)*) => {
        vec![$($content)*]
    };
}

#[macro_export]
              
macro_rules! json_unexpected {
    () => {};
}

#[cfg(feature = "hints")]
#[macro_export]
macro_rules! likely {
    ($e:expr) => {
        unsafe { std::intrinsics::likely($e) }
    };
}

#[cfg(feature = "hints")]
#[macro_export]
macro_rules! unlikely {
    ($e:expr) => {{
        unsafe { std::intrinsics::unlikely($e) }
    }};
}

#[cfg(not(feature = "hints"))]
#[macro_export]
macro_rules! likely {
    ($e:expr) => {
        $e
    };
}

#[cfg(not(feature = "hints"))]
#[macro_export]
macro_rules! unlikely {
    ($e:expr) => {
        $e
    };
}

#[macro_export]
macro_rules! static_cast_i8 {
    ($v:expr) => {
        mem::transmute::<_, i8>($v)
    };
}

#[macro_export]
macro_rules! static_cast_u32 {
    ($v:expr) => {
        mem::transmute::<_, u32>($v)
    };
}

#[macro_export]
macro_rules! static_cast_i64 {
    ($v:expr) => {
        mem::transmute::<_, i64>($v)
    };
}

#[macro_export]
macro_rules! static_cast_u64 {
    ($v:expr) => {
        mem::transmute::<_, u64>($v)
    };
}

#[macro_export]
macro_rules! static_cast_i32 {
    ($v:expr) => {
        mem::transmute::<_, i32>($v)
    };
}

                  
                                                                               
                                                                      
#[macro_export]
macro_rules! stry {
    ($e:expr) => {
        match $e {
            ::std::result::Result::Ok(val) => val,
            ::std::result::Result::Err(err) => return ::std::result::Result::Err(err),
        }
    };
}

            
          
                 
                           
           
                
                                           
                                                                   
     

           
              
                                                          
                                                                                
     
 
