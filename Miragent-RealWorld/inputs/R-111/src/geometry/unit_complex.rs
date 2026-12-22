use approx::{AbsDiffEq, RelativeEq, UlpsEq};
use num_complex::Complex;
use std::fmt;

use crate::base::{Matrix2, Matrix3, Normed, Unit, Vector1, Vector2};
use crate::geometry::{Point2, Rotation2};
use crate::Scalar;
use simba::scalar::RealField;
use simba::simd::SimdRealField;
use std::cmp::{Eq, PartialEq};

                                                                   
   
                                                                                              
                                                                        
                                                                    
   
                  
                                                                        
                                                                                                                                             
                                                                                                                                                                                          
                                                                                                                                                
   
                                    
                                                                                                    
                                                                                                                                                                        
                                                                                                                             
                                                                                  
   
                
                                                                                                                                   
pub type UnitComplex<N> = Unit<Complex<N>>;

impl<N: Scalar + PartialEq> PartialEq for UnitComplex<N> {
    #[inline]
    fn eq(&self, rhs: &Self) -> bool {
        (**self).eq(&**rhs)
    }
}

impl<N: Scalar + Eq> Eq for UnitComplex<N> {}

impl<N: SimdRealField> Normed for Complex<N> {
    type Norm = N::SimdRealField;

    #[inline]
    fn norm(&self) -> N::SimdRealField {
                                                         
                                                   
        (self.re * self.re + self.im * self.im).simd_sqrt()
    }

    #[inline]
    fn norm_squared(&self) -> N::SimdRealField {
                                                         
                                                   
        self.re * self.re + self.im * self.im
    }

    #[inline]
    fn scale_mut(&mut self, n: Self::Norm) {
        self.re *= n;
        self.im *= n;
    }

    #[inline]
    fn unscale_mut(&mut self, n: Self::Norm) {
        self.re /= n;
        self.im /= n;
    }
}

                      
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                                      
       
                 
           
                                    
                                         
                                      
           
    #[inline]
    pub fn angle(&self) -> N {
        self.im.simd_atan2(self.re)
    }

                                       
       
                 
           
                                    
                            
                                          
                                                 
           
    #[inline]
    pub fn sin_angle(&self) -> N {
        self.im
    }

                                         
       
                 
           
                                    
                            
                                          
                                                
           
    #[inline]
    pub fn cos_angle(&self) -> N {
        self.re
    }

                                                              
       
                                                                           
                                                     
    #[inline]
    pub fn scaled_axis(&self) -> Vector1<N> {
        Vector1::new(self.angle())
    }

                                                                      
       
                                                                           
                                                     
                                            
    #[inline]
    pub fn axis_angle(&self) -> Option<(Unit<Vector1<N>>, N)>
    where
        N: RealField,
    {
        let ang = self.angle();

        if ang.is_zero() {
            None
        } else if ang.is_sign_negative() {
            Some((Unit::new_unchecked(Vector1::x()), -ang))
        } else {
            Some((Unit::new_unchecked(-Vector1::<N>::x()), ang))
        }
    }

                                                                      
       
                 
           
                                           
                                    
                                         
                                         
                                                       
           
    #[inline]
    pub fn angle_to(&self, other: &Self) -> N {
        let delta = self.rotation_to(other);
        delta.angle()
    }
}

                               
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                          
       
                 
           
                                    
                                         
                                   
                                                         
                                                        
           
    #[inline]
    #[must_use = "Did you mean to use conjugate_mut()?"]
    pub fn conjugate(&self) -> Self {
        Self::new_unchecked(self.conj())
    }

                                                      
       
                 
           
                                           
                                    
                                        
                                
                                                                                  
                                                                                  
           
    #[inline]
    #[must_use = "Did you mean to use inverse_mut()?"]
    pub fn inverse(&self) -> Self {
        self.conjugate()
    }

                                                                   
       
                 
           
                                           
                                    
                        
                                          
                                               
                             
                                                         
                                                        
           
    #[inline]
    pub fn conjugate_mut(&mut self) {
        let me = self.as_mut_unchecked();
        me.im = -me.im;
    }

                                                  
       
                 
           
                                           
                                    
                        
                                              
                          
                                                                                    
                                                                                    
           
    #[inline]
    pub fn inverse_mut(&mut self) {
        self.conjugate_mut()
    }
}

                            
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                                             
       
                 
           
                                                 
                       
                                                           
                                                              
                                                       
           
    #[inline]
    pub fn to_rotation_matrix(&self) -> Rotation2<N> {
        let r = self.re;
        let i = self.im;

        Rotation2::from_matrix_unchecked(Matrix2::new(r, -i, i, r))
    }

                                                                                                
       
                 
           
                                               
                       
                                                           
                                                              
                                                              
                                                               
                                                   
           
    #[inline]
    pub fn to_homogeneous(&self) -> Matrix3<N> {
        self.to_rotation_matrix().to_homogeneous()
    }
}

                                           
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                           
       
                                                           
       
                 
           
                                           
                                              
                       
                                                           
                                                                            
                                                                                         
           
    #[inline]
    pub fn transform_point(&self, pt: &Point2<N>) -> Point2<N> {
        self * pt
    }

                                                            
       
                                                          
       
                 
           
                                           
                                               
                       
                                                           
                                                                               
                                                                                           
           
    #[inline]
    pub fn transform_vector(&self, v: &Vector2<N>) -> Vector2<N> {
        self * v
    }

                                                                          
       
                 
           
                                           
                                              
                       
                                                           
                                                                                    
                                                                                         
           
    #[inline]
    pub fn inverse_transform_point(&self, pt: &Point2<N>) -> Point2<N> {
                                                                                                  
                                                        
        self.inverse() * pt
    }

                                                                           
       
                 
           
                                           
                                               
                       
                                                           
                                                                                       
                                                                                           
           
    #[inline]
    pub fn inverse_transform_vector(&self, v: &Vector2<N>) -> Vector2<N> {
        self.inverse() * v
    }

                                                                           
       
                 
           
                                           
                                               
                       
                                                           
                                                                                       
                                                                                      
           
    #[inline]
    pub fn inverse_transform_unit_vector(&self, v: &Unit<Vector2<N>>) -> Unit<Vector2<N>> {
        self.inverse() * v
    }
}

                   
impl<N: SimdRealField> UnitComplex<N>
where
    N::Element: SimdRealField,
{
                                                                                                 
       
                   
       
           
                                           
                                              
       
                                                                 
                                                           
       
                                               
       
                                                                      
           
    #[inline]
    pub fn slerp(&self, other: &Self, t: N) -> Self {
        Self::new(self.angle() * (N::one() - t) + other.angle() * t)
    }
}

impl<N: RealField + fmt::Display> fmt::Display for UnitComplex<N> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(f, "UnitComplex angle: {}", self.angle())
    }
}

impl<N: RealField> AbsDiffEq for UnitComplex<N> {
    type Epsilon = N;

    #[inline]
    fn default_epsilon() -> Self::Epsilon {
        N::default_epsilon()
    }

    #[inline]
    fn abs_diff_eq(&self, other: &Self, epsilon: Self::Epsilon) -> bool {
        self.re.abs_diff_eq(&other.re, epsilon) && self.im.abs_diff_eq(&other.im, epsilon)
    }
}

impl<N: RealField> RelativeEq for UnitComplex<N> {
    #[inline]
    fn default_max_relative() -> Self::Epsilon {
        N::default_max_relative()
    }

    #[inline]
    fn relative_eq(
        &self,
        other: &Self,
        epsilon: Self::Epsilon,
        max_relative: Self::Epsilon,
    ) -> bool {
        self.re.relative_eq(&other.re, epsilon, max_relative)
            && self.im.relative_eq(&other.im, epsilon, max_relative)
    }
}

impl<N: RealField> UlpsEq for UnitComplex<N> {
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.re.ulps_eq(&other.re, epsilon, max_ulps)
            && self.im.ulps_eq(&other.im, epsilon, max_ulps)
    }
}
