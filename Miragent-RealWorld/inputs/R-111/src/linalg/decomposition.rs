use crate::storage::Storage;
use crate::{
    Allocator, Bidiagonal, Cholesky, ColPivQR, ComplexField, DefaultAllocator, Dim, DimDiff,
    DimMin, DimMinimum, DimSub, FullPivLU, Hessenberg, Matrix, RealField, Schur, SymmetricEigen,
    SymmetricTridiagonal, LU, QR, SVD, U1, UDU,
};

                                      
   
                                                                                             
                                                                                    
   
                                                                
                                                                     
                                                                                                               
                                                                                                                                               
                                                                                                                                                                             
                                                                                                                                                                                         
                                                                                                                                                                 
impl<N: ComplexField, R: Dim, C: Dim, S: Storage<N, R, C>> Matrix<N, R, C, S> {
                                                                     
    pub fn bidiagonalize(self) -> Bidiagonal<N, R, C>
    where
        R: DimMin<C>,
        DimMinimum<R, C>: DimSub<U1>,
        DefaultAllocator: Allocator<N, R, C>
            + Allocator<N, C>
            + Allocator<N, R>
            + Allocator<N, DimMinimum<R, C>>
            + Allocator<N, DimDiff<DimMinimum<R, C>, U1>>,
    {
        Bidiagonal::new(self.into_owned())
    }

                                                                     
       
                                                                               
    pub fn full_piv_lu(self) -> FullPivLU<N, R, C>
    where
        R: DimMin<C>,
        DefaultAllocator: Allocator<N, R, C> + Allocator<(usize, usize), DimMinimum<R, C>>,
    {
        FullPivLU::new(self.into_owned())
    }

                                                                              
    pub fn lu(self) -> LU<N, R, C>
    where
        R: DimMin<C>,
        DefaultAllocator: Allocator<N, R, C> + Allocator<(usize, usize), DimMinimum<R, C>>,
    {
        LU::new(self.into_owned())
    }

                                                     
    pub fn qr(self) -> QR<N, R, C>
    where
        R: DimMin<C>,
        DefaultAllocator: Allocator<N, R, C> + Allocator<N, R> + Allocator<N, DimMinimum<R, C>>,
    {
        QR::new(self.into_owned())
    }

                                                                            
    pub fn col_piv_qr(self) -> ColPivQR<N, R, C>
    where
        R: DimMin<C>,
        DefaultAllocator: Allocator<N, R, C>
            + Allocator<N, R>
            + Allocator<N, DimMinimum<R, C>>
            + Allocator<(usize, usize), DimMinimum<R, C>>,
    {
        ColPivQR::new(self.into_owned())
    }

                                                                       
    pub fn svd(self, compute_u: bool, compute_v: bool) -> SVD<N, R, C>
    where
        R: DimMin<C>,
        DimMinimum<R, C>: DimSub<U1>,                   
        DefaultAllocator: Allocator<N, R, C>
            + Allocator<N, C>
            + Allocator<N, R>
            + Allocator<N, DimDiff<DimMinimum<R, C>, U1>>
            + Allocator<N, DimMinimum<R, C>, C>
            + Allocator<N, R, DimMinimum<R, C>>
            + Allocator<N, DimMinimum<R, C>>
            + Allocator<N::RealField, DimMinimum<R, C>>
            + Allocator<N::RealField, DimDiff<DimMinimum<R, C>, U1>>,
    {
        SVD::new(self.into_owned(), compute_u, compute_v)
    }

                                                                                              
       
                   
       
                                                                                                
                                                                                                 
                                                                                  
                                                                                                
                                                                                                
                                                 
    pub fn try_svd(
        self,
        compute_u: bool,
        compute_v: bool,
        eps: N::RealField,
        max_niter: usize,
    ) -> Option<SVD<N, R, C>>
    where
        R: DimMin<C>,
        DimMinimum<R, C>: DimSub<U1>,                   
        DefaultAllocator: Allocator<N, R, C>
            + Allocator<N, C>
            + Allocator<N, R>
            + Allocator<N, DimDiff<DimMinimum<R, C>, U1>>
            + Allocator<N, DimMinimum<R, C>, C>
            + Allocator<N, R, DimMinimum<R, C>>
            + Allocator<N, DimMinimum<R, C>>
            + Allocator<N::RealField, DimMinimum<R, C>>
            + Allocator<N::RealField, DimDiff<DimMinimum<R, C>, U1>>,
    {
        SVD::try_new(self.into_owned(), compute_u, compute_v, eps, max_niter)
    }
}

                                 
   
                                                                                        
                                                                                    
   
                                                                      
                                                                           
                                                                                                                           
                                                                                                 
                                                                                                                            
                                                                                                                                 
                                                                                                                        
                                                                                                                    
impl<N: ComplexField, D: Dim, S: Storage<N, D, D>> Matrix<N, D, D, S> {
                                                                      
       
                                                                                                
                                                                   
    pub fn cholesky(self) -> Option<Cholesky<N, D>>
    where
        DefaultAllocator: Allocator<N, D, D>,
    {
        Cholesky::new(self.into_owned())
    }

                                                                 
       
                                                                                                
                                            
    pub fn udu(self) -> Option<UDU<N, D>>
    where
        N: RealField,
        DefaultAllocator: Allocator<N, D> + Allocator<N, D, D>,
    {
        UDU::new(self.into_owned())
    }

                                                                                           
    pub fn hessenberg(self) -> Hessenberg<N, D>
    where
        D: DimSub<U1>,
        DefaultAllocator: Allocator<N, D, D> + Allocator<N, D> + Allocator<N, DimDiff<D, U1>>,
    {
        Hessenberg::new(self.into_owned())
    }

                                                            
    pub fn schur(self) -> Schur<N, D>
    where
        D: DimSub<U1>,                   
        DefaultAllocator: Allocator<N, D, DimDiff<D, U1>>
            + Allocator<N, DimDiff<D, U1>>
            + Allocator<N, D, D>
            + Allocator<N, D>,
    {
        Schur::new(self.into_owned())
    }

                                                                       
       
                                                                                      
                                 
       
                   
       
                                                                                  
                                                                                                
                                                                                                
                                                 
    pub fn try_schur(self, eps: N::RealField, max_niter: usize) -> Option<Schur<N, D>>
    where
        D: DimSub<U1>,                   
        DefaultAllocator: Allocator<N, D, DimDiff<D, U1>>
            + Allocator<N, DimDiff<D, U1>>
            + Allocator<N, D, D>
            + Allocator<N, D>,
    {
        Schur::try_new(self.into_owned(), eps, max_niter)
    }

                                                                 
       
                                                                               
    pub fn symmetric_eigen(self) -> SymmetricEigen<N, D>
    where
        D: DimSub<U1>,
        DefaultAllocator: Allocator<N, D, D>
            + Allocator<N, DimDiff<D, U1>>
            + Allocator<N::RealField, D>
            + Allocator<N::RealField, DimDiff<D, U1>>,
    {
        SymmetricEigen::new(self.into_owned())
    }

                                                                                         
                               
       
                                                                               
       
                   
       
                                                                                  
                                                                                                
                                                                                                
                                                 
    pub fn try_symmetric_eigen(
        self,
        eps: N::RealField,
        max_niter: usize,
    ) -> Option<SymmetricEigen<N, D>>
    where
        D: DimSub<U1>,
        DefaultAllocator: Allocator<N, D, D>
            + Allocator<N, DimDiff<D, U1>>
            + Allocator<N::RealField, D>
            + Allocator<N::RealField, DimDiff<D, U1>>,
    {
        SymmetricEigen::try_new(self.into_owned(), eps, max_niter)
    }

                                                                 
       
                                                                               
    pub fn symmetric_tridiagonalize(self) -> SymmetricTridiagonal<N, D>
    where
        D: DimSub<U1>,
        DefaultAllocator: Allocator<N, D, D> + Allocator<N, DimDiff<D, U1>>,
    {
        SymmetricTridiagonal::new(self.into_owned())
    }
}
