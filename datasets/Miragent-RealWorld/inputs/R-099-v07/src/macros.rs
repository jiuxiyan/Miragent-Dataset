                                                                                

                                                        
   

#[macro_use]
              
pub mod internal;

                                                                               

                                                                             
                                                                                
                                                                             
                                                                          
                                                                             
                        

                                                                       
                                                                             
                                                                             
                            

                                                                            
         

          

       
                       

                      
                       
                  
                   
            
             
                                                   
                      
                  
            
                    
   
   
#[macro_export]
macro_rules! bits {
	                                                    

	                             
	($order:ident, $store:ident; $($val:expr),* $(,)?) => {{
		static DATA: &[$store] = &$crate::__bits_store_array!(
			$order, $store; $($val),*
		);
		&$crate::__bits_from_slice!(
			$order, $store, $crate::__count!($($val),*), DATA
		)
	}};
	                                                                           
                                                                          
                                                                           
                                                                            
                                                                           
   
	($order:path, $store:ident; $($val:expr),* $(,)?) => {{
		static DATA: &[$store] = &$crate::__bits_store_array!(
			$order, $store; $($val),*
		);
		&$crate::__bits_from_slice!(
			$order, $store, $crate::__count!($($val),*), DATA
		)
	}};

	                                  
	($order:ident; $($val:expr),* $(,)?) => {
		$crate::bits!($order, usize; $($val),*)
	};
	($order:path; $($val:expr),* $(,)?) => {
		$crate::bits!($order, usize; $($val),*)
	};

	                            
	($($val:expr),* $(,)?) => {
		$crate::bits!(Local, usize; $($val),*)
	};

	                                     
	                                                                     

	                             
	($order:ident, $store:ident; $val:expr; $len:expr) => {{
		static DATA: &[$store] = &[
			$crate::__extend_bool!($val, $store);
			$crate::store::elts::<$store>($len)
		];
		&$crate::__bits_from_slice!($order, $store, $len, DATA)
	}};
	($order:path, $store:ident; $val:expr; $len:expr) => {{
		static DATA: &[$store] = &[
			$crate::__extend_bool!($val, $store);
			$crate::store::elts::<$store>($len)
		];
		&$crate::__bits_from_slice!($order, $store, $len, DATA)
	}};

	                                  
	($order:ident; $val:expr; $len:expr) => {
		$crate::bits!($order, usize; $val; $len)
	};
	($order:path; $val:expr; $len:expr) => {
		$crate::bits!($order, usize; $val; $len)
	};

	                            
	($val:expr; $len:expr) => {
		$crate::bits!(Local, usize; $val; $len)
	};
}

                                                                            

                                                                               
                                                                              
                                                                               
                                                                               
                                                         

                                                                         
                                                                             
                                                                             
                            

                                                                              
         

          

       
                       

                        
                         
                    
                     
              
               
                        
                    
              
   
   
#[cfg(feature = "alloc")]
#[macro_export]
macro_rules! bitvec {
	                                                                           
	                                    
	($order:ty, $store:ident; $val:expr; $rep:expr) => {
		$crate::vec::BitVec::<$order, $store>::repeat($val != 0, $rep)
	};
	($order:ty; $val:expr; $rep:expr) => {
		$crate::bitvec!($order, usize; $val; $rep)
	};
	($val:expr; $rep:expr) => {
		$crate::bitvec!($crate::order::Local, usize; $val; $rep)
	};

	                                             
	($($arg:tt)*) => {{
		let bits: &'static $crate::slice::BitSlice::<_, _> = $crate::bits!($($arg)*);
		$crate::vec::BitVec::from_bitslice(bits)
	}};
}

                                                                               

                                                                              
                                                                             
          

                          
   
#[cfg(feature = "alloc")]
#[macro_export]
macro_rules! bitbox {
	($($arg:tt)*) => {
		$crate::bitvec![$($arg)*].into_boxed_bitslice()
	};
}

            
           
                         
                    
       
       
   

        
                          
                           
              
                    
                    
                        
                        
                         
                         
                         
                         

                                       

                         
                         

   

               
                     
                     
                         
                         
                          
                          
                          
                          

                                       

                          
                          

   
  

        
                          
                             
                
                      
                      
                          
                          
                           
                           
                           
                           

                                       

                           
                           

   

                 
                       
                       
                           
                           
                            
                            
                            
                            

                                       

                            
                            

   
  

        
                          
                             
                
                      
                      
                          
                          
                           
                           
                           
                           

                                       

                           
                           

   

                 
                       
                       
                           
                           
                            
                            
                            
                            

                                       

                            
                            

   
  
 
