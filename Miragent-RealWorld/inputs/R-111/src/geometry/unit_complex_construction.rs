#[cfg(feature = "arbitrary")]
use quickcheck::{Arbitrary, Gen};

use num::One;
use num_complex::Complex;
use rand::distributions::{Distribution, OpenClosed01, Standard};
use rand::Rng;

use crate::base::dimension::{U1, U2};
use crate::base::storage::Storage;
use crate::base::{Matrix2, Unit, Vector, Vector2};
use crate::geometry::{Rotation2, UnitComplex};
use simba::scalar::RealField;
use simba::simd::SimdRealField;

              
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                        
       
                 
           
                                    
                                           
                                         
       
                                      
                                      
           
    #[inline]
    pub fn identity() -> Self {
        Self::new_unchecked(Complex::new(N::one(), N::zero()))
    }
}

                                           
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                                                          
       
                 
       
           
                                           
                       
                                              
                                                           
       
                                                                                 
           
    #[inline]
    pub fn new(angle: N) -> Self {
        let (sin, cos) = angle.simd_sin_cos();
        Self::from_cos_sin_unchecked(cos, sin)
    }

                                                                                    
       
                                   
       
                 
       
           
                                           
                       
                                              
                                                                  
       
                                                                                 
           
                            
    #[inline]
    pub fn from_angle(angle: N) -> Self {
        Self::new(angle)
    }

                                                                                        
       
                                                                                           
                                                                                 
       
                 
       
           
                                           
                       
                                                       
                                           
                                                                                
       
                                                                                 
           
    #[inline]
    pub fn from_cos_sin_unchecked(cos: N, sin: N) -> Self {
        Self::new_unchecked(Complex::new(cos, sin))
    }

                                                                                                 
       
                                                                           
                                                         
    #[inline]
    pub fn from_scaled_axis<SB: Storage<N, U1>>(axisangle: Vector<N, U1, SB>) -> Self {
        Self::from_angle(axisangle[0])
    }
}

                                                               
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                      
       
                                
       
                 
           
                                   
                                   
                                    
                            
                                          
                                                                           
           
    #[inline]
    pub fn complex(&self) -> &Complex<N> {
        self.as_ref()
    }

                                                                
       
                                                    
    #[inline]
    pub fn from_complex(q: Complex<N>) -> Self {
        Self::from_complex_and_get(q).0
    }

                                                                
       
                                                                                                    
    #[inline]
    pub fn from_complex_and_get(q: Complex<N>) -> (Self, N) {
        let norm = (q.im * q.im + q.re * q.re).simd_sqrt();
        (Self::new_unchecked(q / norm), norm)
    }

                                                                                 
       
                 
           
                                                 
                                      
                                                              
                                                   
           
                                                
    #[inline]
    pub fn from_rotation_matrix(rotmat: &Rotation2<N>) -> Self {
        Self::new_unchecked(Complex::new(rotmat[(0, 0)], rotmat[(1, 0)]))
    }

                                                                 
       
                                                                     
                                                                        
                                                                      
                       
    pub fn from_basis_unchecked(basis: &[Vector2<N>; 2]) -> Self {
        let mat = Matrix2::from_columns(&basis[..]);
        let rot = Rotation2::from_matrix_unchecked(mat);
        Self::from_rotation_matrix(&rot)
    }

                                                                                               
       
                                                                            
                                                     
                                                                                                          
    pub fn from_matrix(m: &Matrix2<N>) -> Self
    where
        N: RealField,
    {
        Rotation2::from_matrix(m).into()
    }

                                                                                               
       
                                                                                                          
       
                    
       
                                                                            
                                                                                               
                                                                                                           
                                                                                                                     
                                                                                                            
                                       
    pub fn from_matrix_eps(m: &Matrix2<N>, eps: N, max_iter: usize, guess: Self) -> Self
    where
        N: RealField,
    {
        let guess = Rotation2::from(guess);
        Rotation2::from_matrix_eps(m, eps, max_iter, guess).into()
    }

                                                                           
       
                                                                           
       
                 
           
                                           
                                    
                                         
                                         
                                             
       
                                                 
                                                           
           
    #[inline]
    pub fn rotation_to(&self, other: &Self) -> Self {
        other / self
    }

                                                                 
       
                                                                                      
                            
       
                 
           
                                           
                                    
                                         
                                
                                                     
           
    #[inline]
    pub fn powf(&self, n: N) -> Self {
        Self::from_angle(self.angle() * n)
    }
}

                                   
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                                                          
                  
       
                 
           
                                           
                                               
                                       
                                       
                                                        
                                        
                                                  
           
    #[inline]
    pub fn rotation_between<SB, SC>(a: &Vector<N, U2, SB>, b: &Vector<N, U2, SC>) -> Self
    where
        N: RealField,
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
        Self::scaled_rotation_between(a, b, N::one())
    }

                                                                                            
                                           
       
                 
           
                                           
                                               
                                       
                                       
                                                                     
                                                                     
                                                                                       
                                                                  
           
    #[inline]
    pub fn scaled_rotation_between<SB, SC>(
        a: &Vector<N, U2, SB>,
        b: &Vector<N, U2, SC>,
        s: N,
    ) -> Self
    where
        N: RealField,
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
                                                
        if let (Some(na), Some(nb)) = (
            Unit::try_new(a.clone_owned(), N::zero()),
            Unit::try_new(b.clone_owned(), N::zero()),
        ) {
            Self::scaled_rotation_between_axis(&na, &nb, s)
        } else {
            Self::identity()
        }
    }

                                                                                          
                  
       
                 
           
                                           
                                                     
                                                            
                                                            
                                                             
                                        
                                                  
           
    #[inline]
    pub fn rotation_between_axis<SB, SC>(
        a: &Unit<Vector<N, U2, SB>>,
        b: &Unit<Vector<N, U2, SC>>,
    ) -> Self
    where
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
        Self::scaled_rotation_between_axis(a, b, N::one())
    }

                                                                                            
                                           
       
                 
           
                                           
                                                     
                                                            
                                                            
                                                                          
                                                                          
                                                                                       
                                                                  
           
    #[inline]
    pub fn scaled_rotation_between_axis<SB, SC>(
        na: &Unit<Vector<N, U2, SB>>,
        nb: &Unit<Vector<N, U2, SC>>,
        s: N,
    ) -> Self
    where
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
        let sang = na.perp(&nb);
        let cang = na.dot(&nb);

        Self::from_angle(sang.simd_atan2(cang) * s)
    }
}

impl<N: SimdRealField> One for UnitComplex<N>
where
    N::Element: SimdRealField,
{
    #[inline]
    fn one() -> Self {
        Self::identity()
    }
}

impl<N: SimdRealField> Distribution<UnitComplex<N>> for Standard
where
    N::Element: SimdRealField,
    OpenClosed01: Distribution<N>,
{
                                                              
    #[inline]
    fn sample<'a, R: Rng + ?Sized>(&self, rng: &mut R) -> UnitComplex<N> {
        UnitComplex::from_angle(rng.sample(OpenClosed01) * N::simd_two_pi())
    }
}

#[cfg(feature = "arbitrary")]
impl<N: SimdRealField + Arbitrary> Arbitrary for UnitComplex<N>
where
    N::Element: SimdRealField,
{
    #[inline]
    fn arbitrary(g: &mut Gen) -> Self {
        UnitComplex::from_angle(N::arbitrary(g))
    }
}
