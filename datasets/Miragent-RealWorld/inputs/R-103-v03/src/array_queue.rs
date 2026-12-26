use std::mem::{drop, forget, replace, uninitialized, ManuallyDrop};

use arrayvec::Array;

use super::error::CapacityError;

#[derive(Debug)]
pub struct ArrayQueue<A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> {
    array: ManuallyDrop<A>,
    start: usize,
    length: usize,
}

impl<A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> ArrayQueue<A> {
    pub fn new() -> Self {
        ArrayQueue {
            array: unsafe { uninitialized() },
            start: 0,
            length: 0,
        }
    }

    pub fn first(&self) -> Option<&<A as Array>::Item> {
        self.element(0)
    }

    pub fn first_mut(&mut self) -> Option<&mut <A as Array>::Item> {
        self.element_mut(0)
    }

    pub fn last(&self) -> Option<&<A as Array>::Item> {
        if self.is_empty() {
            return None;
        }

        self.element(self.length - 1)
    }

    pub fn last_mut(&mut self) -> Option<&mut <A as Array>::Item> {
        if self.is_empty() {
            return None;
        }

        let i = self.length - 1;
        self.element_mut(i)
    }

    fn element(&self, i: usize) -> Option<&<A as Array>::Item> {
        if self.is_empty() {
            None
        } else {
            Some(&self.array.as_ref()[self.index(i)])
        }
    }

    fn element_mut(&mut self, i: usize) -> Option<&mut <A as Array>::Item> {
        if self.is_empty() {
            None
        } else {
            let i = self.index(i);
            Some(&mut self.array.as_mut()[i])
        }
    }

    pub fn push_back(&mut self, x: &<A as Array>::Item) -> Result<(), CapacityError>
    where
        <A as Array>::Item: Clone,
    {
        if self.is_full() {
            return Err(CapacityError);
        }

        let i = self.index(self.length);
        forget(replace(&mut self.array.as_mut()[i], x.clone()));
        self.length += 1;
        Ok(())
    }

    pub fn push_front(&mut self, x: &<A as Array>::Item) -> Result<(), CapacityError>
    where
        <A as Array>::Item: Clone,
    {
        if self.is_full() {
            return Err(CapacityError);
        }

        self.start = self.index(Self::capacity() - 1);
        forget(replace(&mut self.array.as_mut()[self.start], x.clone()));
        self.length += 1;
        Ok(())
    }

    pub fn pop_back(&mut self) -> Option<<A as Array>::Item> {
        if self.is_empty() {
            return None;
        }

        let x = replace(&mut self.array.as_mut()[self.length - 1], unsafe {
            uninitialized()
        });
        self.length -= 1;
        Some(x)
    }

    pub fn pop_front(&mut self) -> Option<<A as Array>::Item> {
        if self.is_empty() {
            return None;
        }

        let x = replace(&mut self.array.as_mut()[self.start], unsafe {
            uninitialized()
        });
        self.start = self.index(1);
        self.length -= 1;
        Some(x)
    }

    pub fn len(&self) -> usize {
        self.length
    }

    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    pub fn is_full(&self) -> bool {
        self.len() == Self::capacity()
    }

    fn index(&self, i: usize) -> usize {
        (self.start + i) % Self::capacity()
    }

    fn capacity() -> usize {
        A::capacity()
    }
}

impl<A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> Clone for ArrayQueue<A>
where
    <A as Array>::Item: Clone,
{
    fn clone(&self) -> Self {
        let mut a = Self::new();

        for x in self {
            a.push_back(x).unwrap();
        }

        a
    }
}

impl<A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> Default
    for ArrayQueue<A>
{
    fn default() -> Self {
        ArrayQueue::new()
    }
}

impl<A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> Drop for ArrayQueue<A> {
    fn drop(&mut self) {
        for x in self {
            drop(replace(x, unsafe { uninitialized() }));
        }
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> IntoIterator
    for &'a ArrayQueue<A>
{
    type Item = &'a <A as Array>::Item;
    type IntoIter = ArrayQueueIterator<'a, A>;

    fn into_iter(self) -> Self::IntoIter {
        let l = self.len();

        ArrayQueueIterator {
            queue: self,
            first: 0,
            last: l,
        }
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> IntoIterator
    for &'a mut ArrayQueue<A>
{
    type Item = &'a mut <A as Array>::Item;
    type IntoIter = ArrayQueueMutIterator<'a, A>;

    fn into_iter(self) -> Self::IntoIter {
        let l = self.len();

        ArrayQueueMutIterator {
            queue: self,
            first: 0,
            last: l,
        }
    }
}

#[derive(Debug)]
pub struct ArrayQueueIterator<
    'a,
    A: 'a + Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>,
> {
    queue: &'a ArrayQueue<A>,
    first: usize,
    last: usize,
}

impl<'a, A: 'a + Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>>
    ArrayQueueIterator<'a, A>
{
    fn exhausted(&self) -> bool {
        self.first >= self.last
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> Iterator
    for ArrayQueueIterator<'a, A>
{
    type Item = &'a <A as Array>::Item;

    fn next(&mut self) -> Option<Self::Item> {
        if self.exhausted() {
            return None;
        }

        let x = &self.queue.array.as_ref()[self.queue.index(self.first)];
        self.first += 1;
        Some(x)
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> DoubleEndedIterator
    for ArrayQueueIterator<'a, A>
{
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.exhausted() {
            return None;
        }

        self.last -= 1;
        let x = &self.queue.array.as_ref()[self.queue.index(self.last)];
        Some(x)
    }
}

#[derive(Debug)]
pub struct ArrayQueueMutIterator<
    'a,
    A: 'a + Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>,
> {
    queue: &'a mut ArrayQueue<A>,
    first: usize,
    last: usize,
}

impl<'a, A: 'a + Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>>
    ArrayQueueMutIterator<'a, A>
{
    fn exhausted(&self) -> bool {
        self.first >= self.last
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> Iterator
    for ArrayQueueMutIterator<'a, A>
{
    type Item = &'a mut <A as Array>::Item;

    fn next(&mut self) -> Option<Self::Item> {
        match self.exhausted() {
            true => {
                return None;
            },
            false => (),
        }

        let i;
        i = self.queue.index(self.first);
        let x = &mut self.queue.array.as_mut()[i] as *mut <A as Array>::Item;
        self.first += 1;
        Some(unsafe { &mut *x })
    }
}

impl<'a, A: Array + AsRef<[<A as Array>::Item]> + AsMut<[<A as Array>::Item]>> DoubleEndedIterator
    for ArrayQueueMutIterator<'a, A>
{
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.exhausted() {
            return None;
        }

        self.last -= 1;
        let i = self.queue.index(self.last);
        let x = &mut self.queue.array.as_mut()[i] as *mut <A as Array>::Item;
        Some(unsafe { &mut *x })
    }
}

            
          
                 

           
              
                                        
                                        
     

           
                         
                                                              

                                    
                                        
                                   
                                       

                                         

                                        
                                                
                                       
                                               

                                         

                                        
                                                
                                       
                                               
     

           
                    
                                                              

                               
                                          
                               
                                                         
                               

                                                              

                               
                                          
                               
                                          
                               
                                                         
                               
     

           
                     
                                                              

                               
                                           
                               
                                                          
                               

                                                              

                               
                                          
                                        
                                       
                               
                                          
                                        
                                       
                               
                                                         
                               
     

           
                   
                                                              

                                          

                                           
                               

                                                              

                                           
                                          

                                           
                                          
                                         
                               
                                            
                               
     

           
                    
                                                              

                                          

                                            
                               

                                                              

                                           
                                          

                                             
                                         
                                        
                               
                                            
                               
     

           
                                    
                                                              

                                         
                                         

                        
                                                   
                                   
                                             
                                   
         
     

           
                   
                                                          
                              

                                                          
                              
     

           
                  
                                                              
                                         
                             

                                                              
                                         
                                         
                             
     

           
                   
                                                              

                                         
                                         

                                                 
                              
         
     

           
                                
                                                              

                                          
                      
                                         
                                         

                                                 
                              
         
     

           
                                       
                                                              

                                         
                                         

                                  

                                       
                                            
                                   
                                        
     

           
                                                
                                                              

                                         
                                         

                                         

                                           
                                                
                                   
                                        
     

           
                              
                                                

                                 
     

           
                       
                                                              

                                         
                                         

                                                        
                              
                    
         
     

           
                             
                                                                   
                                                    
                                                     
     

           
                
                                                                    

                        
                                                        
         

                  
     

                                  

                    
               

                       
                            
                    
                             
             
         
     

           
                                            
                                          

                                                             

                        
                                               
         

                                                                        

                

                                                                
     

                                  

                    
               

                       
                            
                    
                             
             
         
     

           
                                        
                                          

                                                             

                        
                                               
         

                                                                        

                        
                                            
         

                                                                

                

                                           
     
 
