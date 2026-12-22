// Copyright (c) 2017 Gilad Naaman
//
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:
//
// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.

/// Produces a range instance representing the sub-slice containing the specified member.
///
/// This macro provides 2 forms of differing functionalities.
///
/// The first form is identical to the appearance of the `offset_of!` macro,
/// and just like `offset_of!`, it has no limit on the depth of fields / subscripts used.
///
             
                                         
       
///
/// The second form of `span_of!` returns a sub-slice which starts at one field, and ends at another.
/// The general pattern of this form is:
///
             
                
                                          
                
                                           
   
                        
                            
                              
       
///
/// *Note*:
/// This macro uses recursion in order to resolve the range expressions, so there is a limit to the complexity of the expression.
/// In order to raise the limit, the compiler's recursion limit should be lifted.
///
/// *Note*:
/// This macro may not make much sense when used on structs that are not `#[repr(C, packed)]`
///
/// ## Examples
       
                
                           
   
                      
                  
              
     
   
                      
                  
               
                    
                 
                         
     
   
               
                                               
                                                 
                                                       
   
                                                         
                                                             
                                                         
                                                         
   
                                                                          
                                 
     
       
#[macro_export]
#[cfg(memoffset_constant_expression)]
macro_rules! span_of {
    (@helper $root:ident, [] ..=) => (
        compile_error!("Expected a range, found '..='")
    );
    (@helper $root:ident, [] ..) => (
        compile_error!("Expected a range, found '..'")
    );
    (@helper $root:ident, [] ..= $($field:tt)+) => (
        0..($crate::Transmuter { ptr: &$root.$($field)+ }.int + $crate::size_of(&$root.$($field)+))
    );
    (@helper $root:ident, [] .. $($field:tt)+) => (
        0..$crate::Transmuter { ptr: &$root.$($field)+ }.int
    );
    (@helper $root:ident, $(# $begin:tt)+ [] ..= $($end:tt)+) => (
        $crate::Transmuter { ptr: &$root.$($begin)+ }.int..($crate::Transmuter { ptr: &$root.$($end)+ }.int + $crate::size_of(&$root.$($end)+))
    );
    (@helper $root:ident, $(# $begin:tt)+ [] .. $($end:tt)+) => (
        $crate::Transmuter { ptr: &$root.$($begin)+ }.int..$crate::Transmuter { ptr: &$root.$($end)+ }.int
    );
    (@helper $root:ident, $(# $begin:tt)+ [] ..) => (
        $crate::Transmuter { ptr: &$root.$($begin)+ }.int..$crate::size_of($root)
    );
    (@helper $root:ident, $(# $begin:tt)+ [] ..=) => {
        compile_error!(
            "Found inclusive range to the end of a struct. Did you mean '..' instead of '..='?")
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ) => ({
        let start = $crate::Transmuter { ptr: &$root.$($begin)+ }.int;
        start..(start + $crate::size_of(&$root.$($begin)+))
    });
    (@helper $root:ident, $(# $begin:tt)+ [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, $(#$begin)* #$tt [] $($rest)*)
    };
    (@helper $root:ident, [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, #$tt [] $($rest)*)
    };

    ($parent:ty, $($exp:tt)+) => (unsafe {
        let root: &'static $parent = $crate::Transmuter::<$parent> { int: 0 }.ptr;
        span_of!(@helper root, [] $($exp)*)
    });
}

#[macro_export]
#[cfg(not(memoffset_constant_expression))]
macro_rules! span_of {
    (@helper $root:ident, [] ..=) => {
        compile_error!("Expected a range, found '..='")
    };
    (@helper $root:ident, [] ..) => {
        compile_error!("Expected a range, found '..'")
    };
    (@helper $root:ident, [] ..= $($field:tt)+) => {
        (&$root as *const _ as usize,
         &$root.$($field)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($field)*))
    };
    (@helper $root:ident, [] .. $($field:tt)+) => {
        (&$root as *const _ as usize, &$root.$($field)* as *const _ as usize)
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..= $($end:tt)+) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root.$($end)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($end)*))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] .. $($end:tt)+) => {
        (&$root.$($begin)* as *const _ as usize, &$root.$($end)* as *const _ as usize)
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root as *const _ as usize + $crate::mem::size_of_val(&$root))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..=) => {
        compile_error!(
            "Found inclusive range to the end of a struct. Did you mean '..' instead of '..='?")
    };
    (@helper $root:ident, $(# $begin:tt)+ []) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root.$($begin)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($begin)*))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, $(#$begin)* #$tt [] $($rest)*)
    };
    (@helper $root:ident, [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, #$tt [] $($rest)*)
    };

    ($sty:ty, $($exp:tt)+) => ({
        unsafe {
            let root: $sty = $crate::mem::uninitialized();
            let base = &root as *const _ as usize;
            let (begin, end) = span_of!(@helper root, [] $($exp)*);
            begin-base..end-base
        }
    });
}

            
           
                  

                      
                
               
                   
               
     

           
                      
                                           
                                           
                                            
     

           
                     
                                              
     

           
                     
                          
                      
                   
         

                          
                      
                   
                        
                     
                              
         

                                   
                                             
                                                 
                                                       

                                                    
                                                     
                                                  
                                                       
     

           
                  
                  
                       
                     
         

                  
                     
                   
                        
                      
                              
         

                                              
                                               
                                              
                                                
                                                 
                                                  
                                               
                                                
                                                   
                                                    
                                                 
                                                  
                                                    
                                                     
                                                       
                                                        
                   
                                
                                                       
          
                   
                                
                                                       
          

                   
                                
                                                       
          
                   
                                  
                                                         
          
                   
                                 
                                                    
          
                   
                                  
                                                                                 
          
                   
                                     
                                                                                
          
     
 
