use crate::allocator::Allocator;
use crate::storage::Storage;
use crate::{DefaultAllocator, Dim, Matrix, RowVectorN, Scalar, VectorN, VectorSliceN, U1};
use num::Zero;
use simba::scalar::{ClosedAdd, Field, SupersetOf};

                                 
impl<N: Scalar, R: Dim, C: Dim, S: Storage<N, R, C>> Matrix<N, R, C, S> {
                                                                                              
                                                    
    #[inline]
    pub fn compress_rows(
        &self,
        f: impl Fn(VectorSliceN<N, R, S::RStride, S::CStride>) -> N,
    ) -> RowVectorN<N, C>
    where
        DefaultAllocator: Allocator<N, U1, C>,
    {
        let ncols = self.data.shape().1;
        let mut res: RowVectorN<N, C> =
            unsafe { crate::unimplemented_or_uninitialized_generic!(U1, ncols) };

        for i in 0..ncols.value() {
                                                    
            unsafe {
                *res.get_unchecked_mut((0, i)) = f(self.column(i));
            }
        }

        res
    }

                                                                                                 
                                                    
       
                                                                
    #[inline]
    pub fn compress_rows_tr(
        &self,
        f: impl Fn(VectorSliceN<N, R, S::RStride, S::CStride>) -> N,
    ) -> VectorN<N, C>
    where
        DefaultAllocator: Allocator<N, C>,
    {
        let ncols = self.data.shape().1;
        let mut res: VectorN<N, C> =
            unsafe { crate::unimplemented_or_uninitialized_generic!(ncols, U1) };

        for i in 0..ncols.value() {
                                                    
            unsafe {
                *res.vget_unchecked_mut(i) = f(self.column(i));
            }
        }

        res
    }

                                                                                                
    #[inline]
    pub fn compress_columns(
        &self,
        init: VectorN<N, R>,
        f: impl Fn(&mut VectorN<N, R>, VectorSliceN<N, R, S::RStride, S::CStride>),
    ) -> VectorN<N, R>
    where
        DefaultAllocator: Allocator<N, R>,
    {
        let mut res = init;

        for i in 0..self.ncols() {
            f(&mut res, self.column(i))
        }

        res
    }
}

                                  
impl<N: Scalar, R: Dim, C: Dim, S: Storage<N, R, C>> Matrix<N, R, C, S> {
      
      
                       
      
       
                                                   
       
                 
       
           
                                  
       
                                             
                                              
                                  
           
    #[inline]
    pub fn sum(&self) -> N
    where
        N: ClosedAdd + Zero,
    {
        self.iter().cloned().fold(N::zero(), |a, b| a + b)
    }

                                               
       
                                                                                 
       
                 
       
           
                                               
                                                 
       
                                             
                                              
                                                                
       
                                               
                                                          
           
    #[inline]
    pub fn row_sum(&self) -> RowVectorN<N, C>
    where
        N: ClosedAdd + Zero,
        DefaultAllocator: Allocator<N, U1, C>,
    {
        self.compress_rows(|col| col.sum())
    }

                                                                                                         
       
                 
       
           
                                               
                                           
       
                                             
                                              
                                                                
       
                                               
                                                          
           
    #[inline]
    pub fn row_sum_tr(&self) -> VectorN<N, C>
    where
        N: ClosedAdd + Zero,
        DefaultAllocator: Allocator<N, C>,
    {
        self.compress_rows_tr(|col| col.sum())
    }

                                                  
       
                 
       
           
                                               
                                           
       
                                             
                                              
                                                            
       
                                               
                                                            
           
    #[inline]
    pub fn column_sum(&self) -> VectorN<N, R>
    where
        N: ClosedAdd + Zero,
        DefaultAllocator: Allocator<N, R>,
    {
        let nrows = self.data.shape().0;
        self.compress_columns(VectorN::zeros_generic(nrows, U1), |out, col| {
            *out += col;
        })
    }

      
      
                            
      
       
                                                        
       
                 
       
           
                                           
                                  
       
                                             
                                              
                                                                         
           
    #[inline]
    pub fn variance(&self) -> N
    where
        N: Field + SupersetOf<f64>,
    {
        if self.is_empty() {
            N::zero()
        } else {
            let val = self.iter().cloned().fold((N::zero(), N::zero()), |a, b| {
                (a.0 + b.inlined_clone() * b.inlined_clone(), a.1 + b)
            });
            let denom = N::one() / crate::convert::<_, N>(self.len() as f64);
            let vd = val.1 * denom.inlined_clone();
            val.0 * denom - vd.inlined_clone() * vd
        }
    }

                                                    
       
                                                                                 
                 
       
           
                                                
       
                                             
                                              
                                                                        
           
    #[inline]
    pub fn row_variance(&self) -> RowVectorN<N, C>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, U1, C>,
    {
        self.compress_rows(|col| col.variance())
    }

                                                                                                              
       
                 
       
           
                                             
       
                                             
                                              
                                                                        
           
    #[inline]
    pub fn row_variance_tr(&self) -> VectorN<N, C>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, C>,
    {
        self.compress_rows_tr(|col| col.variance())
    }

                                                       
       
                 
       
           
                                           
                                             
       
                                             
                                              
                                                                                                       
           
    #[inline]
    pub fn column_variance(&self) -> VectorN<N, R>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, R>,
    {
        let (nrows, ncols) = self.data.shape();

        let mut mean = self.column_mean();
        mean.apply(|e| -(e.inlined_clone() * e));

        let denom = N::one() / crate::convert::<_, N>(ncols.value() as f64);
        self.compress_columns(mean, |out, col| {
            for i in 0..nrows.value() {
                unsafe {
                    let val = col.vget_unchecked(i);
                    *out.vget_unchecked_mut(i) +=
                        denom.inlined_clone() * val.inlined_clone() * val.inlined_clone()
                }
            }
        })
    }

      
      
                        
      
       
                                                    
       
                 
       
           
                                  
       
                                             
                                              
                                  
           
    #[inline]
    pub fn mean(&self) -> N
    where
        N: Field + SupersetOf<f64>,
    {
        if self.is_empty() {
            N::zero()
        } else {
            self.sum() / crate::convert(self.len() as f64)
        }
    }

                                                
       
                                                                             
       
                 
       
           
                                                
       
                                             
                                              
                                                                 
           
    #[inline]
    pub fn row_mean(&self) -> RowVectorN<N, C>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, U1, C>,
    {
        self.compress_rows(|col| col.mean())
    }

                                                                                                          
       
                 
       
           
                                             
       
                                             
                                              
                                                                 
           
    #[inline]
    pub fn row_mean_tr(&self) -> VectorN<N, C>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, C>,
    {
        self.compress_rows_tr(|col| col.mean())
    }

                                                   
       
                 
       
           
                                             
       
                                             
                                              
                                                            
           
    #[inline]
    pub fn column_mean(&self) -> VectorN<N, R>
    where
        N: Field + SupersetOf<f64>,
        DefaultAllocator: Allocator<N, R>,
    {
        let (nrows, ncols) = self.data.shape();
        let denom = N::one() / crate::convert::<_, N>(ncols.value() as f64);
        self.compress_columns(VectorN::zeros_generic(nrows, U1), |out, col| {
            out.axpy(denom.inlined_clone(), &col, N::one())
        })
    }
}
