use crate::storage::Storage;
use crate::{ComplexField, Dim, Matrix, Scalar, SimdComplexField, SimdPartialOrd, Vector};
use num::{Signed, Zero};
use simba::simd::SimdSigned;

                                     
impl<N: Scalar, R: Dim, C: Dim, S: Storage<N, R, C>> Matrix<N, R, C, S> {
                                                                                    
                 
           
                                
                                                             
                                                               
           
    #[inline]
    pub fn amax(&self) -> N
    where
        N: Zero + SimdSigned + SimdPartialOrd,
    {
        self.fold_with(
            |e| e.unwrap_or(&N::zero()).simd_abs(),
            |a, b| a.simd_max(b.simd_abs()),
        )
    }

                                                                                
                 
           
                                           
                                
                                     
                                   
                                                  
           
    #[inline]
    pub fn camax(&self) -> N::SimdRealField
    where
        N: SimdComplexField,
    {
        self.fold_with(
            |e| e.unwrap_or(&N::zero()).simd_norm1(),
            |a, b| a.simd_max(b.simd_norm1()),
        )
    }

                                                     
                 
           
                                
                                                            
                                                               
                                                      
           
    #[inline]
    pub fn max(&self) -> N
    where
        N: SimdPartialOrd + Zero,
    {
        self.fold_with(
            |e| e.map(|e| e.inlined_clone()).unwrap_or_else(N::zero),
            |a, b| a.simd_max(b.inlined_clone()),
        )
    }

                                                                                     
                 
           
                                
                                                              
                                                              
           
    #[inline]
    pub fn amin(&self) -> N
    where
        N: Zero + SimdPartialOrd + SimdSigned,
    {
        self.fold_with(
            |e| e.map(|e| e.simd_abs()).unwrap_or_else(N::zero),
            |a, b| a.simd_min(b.simd_abs()),
        )
    }

                                                                                 
                 
           
                                           
                                
                                     
                                   
                                                  
           
    #[inline]
    pub fn camin(&self) -> N::SimdRealField
    where
        N: SimdComplexField,
    {
        self.fold_with(
            |e| {
                e.map(|e| e.simd_norm1())
                    .unwrap_or_else(N::SimdRealField::zero)
            },
            |a, b| a.simd_min(b.simd_norm1()),
        )
    }

                                                      
                 
           
                                
                                                             
                                                           
                                                      
           
    #[inline]
    pub fn min(&self) -> N
    where
        N: SimdPartialOrd + Zero,
    {
        self.fold_with(
            |e| e.map(|e| e.inlined_clone()).unwrap_or_else(N::zero),
            |a, b| a.simd_min(b.inlined_clone()),
        )
    }

                                                                                   
       
                   
       
           
                                   
                                
                                   
                                  
                                                                                                            
                                                                                                              
                                              
           
    #[inline]
    pub fn icamax_full(&self) -> (usize, usize)
    where
        N: ComplexField,
    {
        assert!(!self.is_empty(), "The input matrix must not be empty.");

        let mut the_max = unsafe { self.get_unchecked((0, 0)).norm1() };
        let mut the_ij = (0, 0);

        for j in 0..self.ncols() {
            for i in 0..self.nrows() {
                let val = unsafe { self.get_unchecked((i, j)).norm1() };

                if val > the_max {
                    the_max = val;
                    the_ij = (i, j);
                }
            }
        }

        the_ij
    }
}

impl<N: Scalar + PartialOrd + Signed, R: Dim, C: Dim, S: Storage<N, R, C>> Matrix<N, R, C, S> {
                                                                                   
       
                   
       
           
                                  
                                             
                                              
                                             
           
    #[inline]
    pub fn iamax_full(&self) -> (usize, usize) {
        assert!(!self.is_empty(), "The input matrix must not be empty.");

        let mut the_max = unsafe { self.get_unchecked((0, 0)).abs() };
        let mut the_ij = (0, 0);

        for j in 0..self.ncols() {
            for i in 0..self.nrows() {
                let val = unsafe { self.get_unchecked((i, j)).abs() };

                if val > the_max {
                    the_max = val;
                    the_ij = (i, j);
                }
            }
        }

        the_ij
    }
}

                                                                              
                                                               
impl<N: Scalar, D: Dim, S: Storage<N, D>> Vector<N, D, S> {
                                                                                                   
       
                   
       
           
                                   
                                
                                   
                                
                                                                                                           
                                    
           
    #[inline]
    pub fn icamax(&self) -> usize
    where
        N: ComplexField,
    {
        assert!(!self.is_empty(), "The input vector must not be empty.");

        let mut the_max = unsafe { self.vget_unchecked(0).norm1() };
        let mut the_i = 0;

        for i in 1..self.nrows() {
            let val = unsafe { self.vget_unchecked(i).norm1() };

            if val > the_max {
                the_max = val;
                the_i = i;
            }
        }

        the_i
    }

                                                                                    
       
                   
       
           
                                
                                            
                                          
           
    #[inline]
    pub fn argmax(&self) -> (usize, N)
    where
        N: PartialOrd,
    {
        assert!(!self.is_empty(), "The input vector must not be empty.");

        let mut the_max = unsafe { self.vget_unchecked(0) };
        let mut the_i = 0;

        for i in 1..self.nrows() {
            let val = unsafe { self.vget_unchecked(i) };

            if val > the_max {
                the_max = val;
                the_i = i;
            }
        }

        (the_i, the_max.inlined_clone())
    }

                                                                          
       
                   
       
           
                                
                                            
                                  
           
    #[inline]
    pub fn imax(&self) -> usize
    where
        N: PartialOrd,
    {
        self.argmax().0
    }

                                                                                   
       
                   
       
           
                                
                                            
                                   
           
    #[inline]
    pub fn iamax(&self) -> usize
    where
        N: PartialOrd + Signed,
    {
        assert!(!self.is_empty(), "The input vector must not be empty.");

        let mut the_max = unsafe { self.vget_unchecked(0).abs() };
        let mut the_i = 0;

        for i in 1..self.nrows() {
            let val = unsafe { self.vget_unchecked(i).abs() };

            if val > the_max {
                the_max = val;
                the_i = i;
            }
        }

        the_i
    }

                                                                                     
       
                   
       
           
                                
                                            
                                           
           
    #[inline]
    pub fn argmin(&self) -> (usize, N)
    where
        N: PartialOrd,
    {
        assert!(!self.is_empty(), "The input vector must not be empty.");

        let mut the_min = unsafe { self.vget_unchecked(0) };
        let mut the_i = 0;

        for i in 1..self.nrows() {
            let val = unsafe { self.vget_unchecked(i) };

            if val < the_min {
                the_min = val;
                the_i = i;
            }
        }

        (the_i, the_min.inlined_clone())
    }

                                                                           
       
                   
       
           
                                
                                            
                                  
           
    #[inline]
    pub fn imin(&self) -> usize
    where
        N: PartialOrd,
    {
        self.argmin().0
    }

                                                                                    
       
                   
       
           
                                
                                            
                                   
           
    #[inline]
    pub fn iamin(&self) -> usize
    where
        N: PartialOrd + Signed,
    {
        assert!(!self.is_empty(), "The input vector must not be empty.");

        let mut the_min = unsafe { self.vget_unchecked(0).abs() };
        let mut the_i = 0;

        for i in 1..self.nrows() {
            let val = unsafe { self.vget_unchecked(i).abs() };

            if val < the_min {
                the_min = val;
                the_i = i;
            }
        }

        the_i
    }
}
