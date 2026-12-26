use std::{
    cell::UnsafeCell,
    ops::{Index, IndexMut},
};

/// A high-performance stock pool stores all data in arrays indexed by stock code.
/// Separate arrays hold the Shanghai main board, Shenzhen main board, ChiNext and STAR Market stocks.
/// Each array has a fixed length based on the number of A-shares on that board. For example, 1,500 Shanghai main board stocks require 1,500 entries.
pub struct StockPool<T> {
    stock_list: [Vec<UnsafeCell<Option<T>>>; 10],
}

impl<T: Default> StockPool<T> {
    // A stock pool that generates default values.
    #[deprecated(note = "plase use new_default")]
    #[must_use]
    pub fn new() -> StockPool<T> {
        Self::new_default()
    }

    #[must_use]
    pub fn new_default() -> StockPool<T> {
        let get = || {
            let mut add_v = Vec::with_capacity(9999);
            for _ in 0..10_0000 {
                add_v.push(UnsafeCell::new(Some(T::default())));
            }
            add_v
        };
        StockPool {
            stock_list: [
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
            ],
        }
    }
}

impl<T> StockPool<T> {
    // Initialize the stock pool. Call insert to populate it after initialization.
    #[must_use]
    pub fn new_empty() -> StockPool<T> {
        let get = || {
            let mut add_v = Vec::with_capacity(9999);
            for _ in 0..10_0000 {
                add_v.push(UnsafeCell::new(None));
            }
            add_v
        };
        StockPool {
            stock_list: [
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
                get(),
            ],
        }
    }

    #[must_use]
    pub fn len(&self) -> usize {
        self.all_items().len()
    }

    #[inline(always)]
    fn _get<'a>(&'a self, i7: i32) -> &'a mut Option<T> {
        // Optimized implementation
        let i7 = i7 as usize;
        let i6 = i7 % 1_000_000;
        let i = i6 / 1000_00;
        let i5 = i6 % 1000_00;
        let r = &self.stock_list[i]
            .get(i5)
            .unwrap_or_else(|| unreachable!("\u{80a1}\u{7968}\u{4ee3}\u{7801}\u{5728}\u{80a1}\u{7968}\u{6c60}\u{4e2d}\u{4e0d}\u{5b58}\u{5728}: {i7}({i}-{i5})")); // Stock code missing from the pool.
        unsafe { &mut *r.get() }
    }

    pub fn all_items(&self) -> Vec<&T> {
        let mut items = Vec::new();
        for ele in self.stock_list.iter() {
            for ele in ele {
                if let Some(item) = unsafe { &*ele.get() } {
                    items.push(item);
                }
            }
        }

        items
    }

    #[inline(always)]
    pub fn is_empty(&self, i7: i32) -> bool {
        self._get(i7).is_none()
    }

    /// Get stock data using a seven-digit code. A leading 1 identifies Shanghai and 2 identifies Shenzhen. The last six digits are the usual stock code.
    #[inline(always)]
    pub fn get(&self, i7: i32) -> Option<&T> {
        self._get(i7).as_ref()
    }

    #[inline(always)]
    pub fn get_unchecked(&self, i7: i32) -> &T {
        self._get(i7)
            .as_ref()
            .unwrap_or_else(|| unreachable!("\u{80a1}\u{7968}\u{6570}\u{636e}\u{4e3a}\u{7a7a}: {i7}")) // No stock data.
    }

    #[inline(always)]
    pub fn get_mut(&self, i7: i32) -> Option<&mut T> {
        self._get(i7).as_mut()
    }

    #[inline(always)]
    pub fn insert(&self, i7: i32, val: T) -> Option<T> {
        self._get(i7).replace(val)
    }

    #[inline(always)]
    pub fn remove(&self, i7: i32) -> Option<T> {
        self._get(i7).take()
    }
}

impl<T: Default> Index<i32> for StockPool<T> {
    type Output = T;
    fn index(&self, i7: i32) -> &Self::Output {
        self.get(i7)
            .unwrap_or_else(|| unreachable!("\u{80a1}\u{7968}\u{4ee3}\u{7801}\u{5728}\u{80a1}\u{7968}\u{6c60}\u{4e2d}\u{4e0d}\u{5b58}\u{5728}: {}", i7)) // Stock code missing from the pool.
    }
}

impl<T: Default> IndexMut<i32> for StockPool<T> {
    fn index_mut(&mut self, i7: i32) -> &mut Self::Output {
        self.get_mut(i7)
            .unwrap_or_else(|| unreachable!("\u{80a1}\u{7968}\u{4ee3}\u{7801}\u{5728}\u{80a1}\u{7968}\u{6c60}\u{4e2d}\u{4e0d}\u{5b58}\u{5728}: {}", i7)) // Stock code missing from the pool.
    }
}

unsafe impl<T: Sync> Sync for StockPool<T> {}
unsafe impl<T: Send> Send for StockPool<T> {}

// impl iter
// impl <T> Iterator for StockPool<T> {
//     type Item = T;
//     fn next(&mut self) -> Option<Self::Item> {
//         todo!()
//     }
// }

// impl<T: Default + Debug> IndexMut<i32> for StockPool<T> {
//     type Output = T;
//     fn index_mut(&mut self, index: i32) -> &mut Self::Output {
//         self.get(i7)
//             .expect(format!("Stock code missing from pool: {}", i7).as_str())
//     }
// }

       
                      
                                           
                       

                                             
                              
                                                                
                                   

                                               
                                 

                                                
                                        
                                                                                                                         

                                                  
                                              

                                               
                                                                

                                                  
                                              
 

       
                        
                                           
                       

                                             
                        
                                               
     
                        
                                               
     
                        
                                               
     
                        
                                             
     

                        
                                               
     

                        
                                               
     

                        
                               
                                                     
     
                        
                                                    
     
                        
                               
                                                     
     
                        
                             
                                                     
     

                        
                                                    
     
                        
                                                    
     
 
