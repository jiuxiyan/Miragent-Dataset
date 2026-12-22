use approx::{AbsDiffEq, RelativeEq, UlpsEq};
use num::Zero;
use std::fmt;
#[cfg(feature = "abomonation-serialize")]
use std::io::{Result as IOResult, Write};

#[cfg(feature = "serde-serialize")]
use crate::base::storage::Owned;
#[cfg(feature = "serde-serialize")]
use serde::{Deserialize, Deserializer, Serialize, Serializer};

#[cfg(feature = "abomonation-serialize")]
use abomonation::Abomonation;

use simba::scalar::{ClosedNeg, RealField};
use simba::simd::{SimdBool, SimdOption, SimdRealField};

use crate::base::dimension::{U1, U3, U4};
use crate::base::storage::{CStride, RStride};
use crate::base::{
    Matrix3, Matrix4, MatrixSlice, MatrixSliceMut, Normed, Scalar, Unit, Vector3, Vector4,
};

use crate::geometry::{Point3, Rotation};

                                                                                         
                                   
#[repr(C)]
#[derive(Debug, Copy, Clone, Hash, PartialEq, Eq)]
pub struct Quaternion<N: Scalar> {
                                                                                            
    pub coords: Vector4<N>,
}

impl<N: Scalar + Zero> Default for Quaternion<N> {
    fn default() -> Self {
        Quaternion {
            coords: Vector4::zeros(),
        }
    }
}

#[cfg(feature = "bytemuck")]
unsafe impl<N: Scalar> bytemuck::Zeroable for Quaternion<N> where Vector4<N>: bytemuck::Zeroable {}

#[cfg(feature = "bytemuck")]
unsafe impl<N: Scalar> bytemuck::Pod for Quaternion<N>
where
    Vector4<N>: bytemuck::Pod,
    N: Copy,
{
}

#[cfg(feature = "abomonation-serialize")]
impl<N: Scalar> Abomonation for Quaternion<N>
where
    Vector4<N>: Abomonation,
{
    unsafe fn entomb<W: Write>(&self, writer: &mut W) -> IOResult<()> {
        self.coords.entomb(writer)
    }

    fn extent(&self) -> usize {
        self.coords.extent()
    }

    unsafe fn exhume<'a, 'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]> {
        self.coords.exhume(bytes)
    }
}

#[cfg(feature = "serde-serialize")]
impl<N: Scalar> Serialize for Quaternion<N>
where
    Owned<N, U4>: Serialize,
{
    fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        self.coords.serialize(serializer)
    }
}

#[cfg(feature = "serde-serialize")]
impl<'a, N: Scalar> Deserialize<'a> for Quaternion<N>
where
    Owned<N, U4>: Deserialize<'a>,
{
    fn deserialize<Des>(deserializer: Des) -> Result<Self, Des::Error>
    where
        Des: Deserializer<'a>,
    {
        let coords = Vector4::<N>::deserialize(deserializer)?;

        Ok(Self::from(coords))
    }
}

impl<N: SimdRealField> Quaternion<N>
where
    N::Element: SimdRealField,
{
                                                               
    #[inline]
    #[deprecated(note = "This method is a no-op and will be removed in a future release.")]
    pub fn into_owned(self) -> Self {
        self
    }

                                                                
    #[inline]
    #[deprecated(note = "This method is a no-op and will be removed in a future release.")]
    pub fn clone_owned(&self) -> Self {
        Self::from(self.coords.clone_owned())
    }

                                   
       
                 
           
                                           
                                   
                                                    
                                         
                                               
           
    #[inline]
    #[must_use = "Did you mean to use normalize_mut()?"]
    pub fn normalize(&self) -> Self {
        Self::from(self.coords.normalize())
    }

                                              
    #[inline]
    pub fn imag(&self) -> Vector3<N> {
        self.coords.xyz()
    }

                                         
       
                 
           
                                   
                                                    
                                 
                                                                                     
           
    #[inline]
    #[must_use = "Did you mean to use conjugate_mut()?"]
    pub fn conjugate(&self) -> Self {
        Self::from_parts(self.w, -self.imag())
    }

                                                    
       
                                              
       
                 
           
                                   
                                                     
                                                         
       
                                                                           
           
    #[inline]
    pub fn lerp(&self, other: &Self, t: N) -> Self {
        self * (N::one() - t) + other * t
    }

                                                       
       
                 
           
                                   
                                                    
                                       
                                       
                                       
           
    #[inline]
    pub fn vector(&self) -> MatrixSlice<N, U3, U1, RStride<N, U4, U1>, CStride<N, U4, U1>> {
        self.coords.fixed_rows::<U3>(0)
    }

                                               
       
                 
           
                                   
                                                    
                                    
           
    #[inline]
    pub fn scalar(&self) -> N {
        self.coords[3]
    }

                                                    
       
                 
           
                                              
                                                    
                                                                          
                                                                                
                                                                     
           
    #[inline]
    pub fn as_vector(&self) -> &Vector4<N> {
        &self.coords
    }

                                    
       
                 
           
                                           
                                   
                                                    
                                                                    
           
    #[inline]
    pub fn norm(&self) -> N {
        self.coords.norm()
    }

                                                  
       
                       
                                     
       
                 
           
                                           
                                   
                                                    
                                                                         
           
    #[inline]
    pub fn magnitude(&self) -> N {
        self.norm()
    }

                                            
       
                 
           
                                   
                                                    
                                                
           
    #[inline]
    pub fn norm_squared(&self) -> N {
        self.coords.norm_squared()
    }

                                                          
       
                               
                                             
       
                 
           
                                   
                                                    
                                                
           
    #[inline]
    pub fn magnitude_squared(&self) -> N {
        self.norm_squared()
    }

                                           
       
                 
           
                                   
                                                     
                                                     
                                      
           
    #[inline]
    pub fn dot(&self, rhs: &Self) -> N {
        self.coords.dot(&rhs.coords)
    }
}

impl<N: SimdRealField> Quaternion<N>
where
    N::Element: SimdRealField,
{
                                                  
       
                                                                                              
       
                 
           
                                           
                                   
                                                    
                                    
       
                                 
                                                                        
       
                             
                                                    
                                    
       
                                 
           
    #[inline]
    #[must_use = "Did you mean to use try_inverse_mut()?"]
    pub fn try_inverse(&self) -> Option<Self>
    where
        N: RealField,
    {
        let mut res = *self;

        if res.try_inverse_mut() {
            Some(res)
        } else {
            None
        }
    }

                                           
       
                                                    
    #[inline]
    #[must_use = "Did you mean to use try_inverse_mut()?"]
    pub fn simd_try_inverse(&self) -> SimdOption<Self> {
        let norm_squared = self.norm_squared();
        let ge = norm_squared.simd_ge(N::simd_default_epsilon());
        SimdOption::new(self.conjugate() / norm_squared, ge)
    }

                                                                     
                                                                                      
                     
       
                 
           
                                           
                                   
                                                    
                                                    
                                                             
                                 
                                                                
    #[inline]
    pub fn inner(&self, other: &Self) -> Self {
        (self * other + other * self).half()
    }

                                                                       
                                                                                      
                     
       
                 
           
                                           
                                   
                                                    
                                                    
                                                               
                                 
                                                                
           
    #[inline]
    pub fn outer(&self, other: &Self) -> Self {
        #[allow(clippy::eq_op)]
        (self * other - other * self).half()
    }

                                                                                      
                                                                                      
                     
       
                 
           
                                           
                                   
                                                    
                                                    
                                                                                                       
                                            
                                                                
           
    #[inline]
    pub fn project(&self, other: &Self) -> Option<Self>
    where
        N: RealField,
    {
        self.inner(other).right_div(other)
    }

                                                                                          
                                                                                      
                     
       
                 
           
                                           
                                   
                                                    
                                                    
                                                                                                         
                                           
                                                                
           
    #[inline]
    pub fn reject(&self, other: &Self) -> Option<Self>
    where
        N: RealField,
    {
        self.outer(other).right_div(other)
    }

                                                   
       
                                                                                               
                                                                                
       
                 
           
                       
                                              
                                                    
                                                             
                              
                                                     
                                                  
           
    pub fn polar_decomposition(&self) -> (N, N, Option<Unit<Vector3<N>>>)
    where
        N: RealField,
    {
        if let Some((q, n)) = Unit::try_new_and_get(*self, N::zero()) {
            if let Some(axis) = Unit::try_new(self.vector().clone_owned(), N::zero()) {
                let angle = q.angle() / crate::convert(2.0f64);

                (n, angle, Some(axis))
            } else {
                (n, N::zero(), None)
            }
        } else {
            (N::zero(), N::zero(), None)
        }
    }

                                                      
       
                 
           
                                           
                                   
                                                    
                                                                                                    
           
    #[inline]
    pub fn ln(&self) -> Self {
        let n = self.norm();
        let v = self.vector();
        let s = self.scalar();

        Self::from_parts(n.simd_ln(), v.normalize() * (s / n).simd_acos())
    }

                                                
       
                 
           
                                           
                                   
                                                              
                                                                                           
           
    #[inline]
    pub fn exp(&self) -> Self {
        self.exp_eps(N::simd_default_epsilon())
    }

                                                                                                           
                                      
       
                 
           
                                           
                                   
                                                              
                                                                                                      
       
                         
                                                          
                                                              
           
    #[inline]
    pub fn exp_eps(&self, eps: N) -> Self {
        let v = self.vector();
        let nn = v.norm_squared();
        let le = nn.simd_le(eps * eps);
        le.if_else(Self::identity, || {
            let w_exp = self.scalar().simd_exp();
            let n = nn.simd_sqrt();
            let nv = v * (w_exp * n.simd_sin() / n);

            Self::from_parts(w_exp * n.simd_cos(), nv)
        })
    }

                                                       
       
                 
           
                                           
                                   
                                                    
                                                                                                                          
           
    #[inline]
    pub fn powf(&self, n: N) -> Self {
        (self.ln() * n).exp()
    }

                                                                                      
       
                 
           
                                              
                                           
                                                              
                                                                      
           
    #[inline]
    pub fn as_vector_mut(&mut self) -> &mut Vector4<N> {
        &mut self.coords
    }

                                                               
       
                 
           
                                              
                                           
         
                                       
                       
                       
                       
         
                                                                      
           
    #[inline]
    pub fn vector_mut(
        &mut self,
    ) -> MatrixSliceMut<N, U3, U1, RStride<N, U4, U1>, CStride<N, U4, U1>> {
        self.coords.fixed_rows_mut::<U3>(0)
    }

                                                  
       
                 
           
                                   
                                                        
                          
                                                                         
           
    #[inline]
    pub fn conjugate_mut(&mut self) {
        self.coords[0] = -self.coords[0];
        self.coords[1] = -self.coords[1];
        self.coords[2] = -self.coords[2];
    }

                                                           
       
                 
           
                                           
                                   
                                                           
       
                                     
                                                                                             
       
                             
                                                           
                                      
           
    #[inline]
    pub fn try_inverse_mut(&mut self) -> N::SimdBool {
        let norm_squared = self.norm_squared();
        let ge = norm_squared.simd_ge(N::simd_default_epsilon());
        *self = ge.if_else(|| self.conjugate() / norm_squared, || *self);
        ge
    }

                                   
       
                 
           
                                           
                                   
                                                        
                          
                                           
           
    #[inline]
    pub fn normalize_mut(&mut self) -> N {
        self.coords.normalize_mut()
    }

                                          
    #[inline]
    pub fn squared(&self) -> Self {
        self * self
    }

                                    
    #[inline]
    pub fn half(&self) -> Self {
        self / crate::convert(2.0f64)
    }

                               
    #[inline]
    pub fn sqrt(&self) -> Self {
        self.powf(crate::convert(0.5))
    }

                                        
       
                                                                      
    #[inline]
    pub fn is_pure(&self) -> bool {
        self.w.is_zero()
    }

                                              
    #[inline]
    pub fn pure(&self) -> Self {
        Self::from_imag(self.imag())
    }

                                   
       
                                                                
    #[inline]
    pub fn left_div(&self, other: &Self) -> Option<Self>
    where
        N: RealField,
    {
        other.try_inverse().map(|inv| inv * self)
    }

                                    
       
                                                                
       
                 
           
                                           
                                   
                                                    
                                                    
                                              
                                                                                                           
                                                                
           
    #[inline]
    pub fn right_div(&self, other: &Self) -> Option<Self>
    where
        N: RealField,
    {
        other.try_inverse().map(|inv| self * inv)
    }

                                            
       
                 
           
                                           
                                   
                                                        
                                                                                                                      
                                 
                                                                
           
    #[inline]
    pub fn cos(&self) -> Self {
        let z = self.imag().magnitude();
        let w = -self.w.simd_sin() * z.simd_sinhc();
        Self::from_parts(self.w.simd_cos() * z.simd_cosh(), self.imag() * w)
    }

                                               
       
                 
           
                                           
                                   
                                                        
                                        
                                                             
           
    #[inline]
    pub fn acos(&self) -> Self {
        let u = Self::from_imag(self.imag().normalize());
        let identity = Self::identity();

        let z = (self + (self.squared() - identity).sqrt()).ln();

        -(u * z)
    }

                                          
       
                 
           
                                           
                                   
                                                        
                                                                                                                    
                                 
                                                                
           
    #[inline]
    pub fn sin(&self) -> Self {
        let z = self.imag().magnitude();
        let w = self.w.simd_cos() * z.simd_sinhc();
        Self::from_parts(self.w.simd_sin() * z.simd_cosh(), self.imag() * w)
    }

                                             
       
                 
           
                                           
                                   
                                                        
                                        
                                                             
           
    #[inline]
    pub fn asin(&self) -> Self {
        let u = Self::from_imag(self.imag().normalize());
        let identity = Self::identity();

        let z = ((u * self) + (identity - self.squared()).sqrt()).ln();

        -(u * z)
    }

                                            
       
                 
           
                                           
                                   
                                                        
                                                                                                                           
                                 
                                                                
           
    #[inline]
    pub fn tan(&self) -> Self
    where
        N: RealField,
    {
        self.sin().right_div(&self.cos()).unwrap()
    }

                                               
       
                 
           
                                           
                                   
                                                        
                                        
                                                             
           
    #[inline]
    pub fn atan(&self) -> Self
    where
        N: RealField,
    {
        let u = Self::from_imag(self.imag().normalize());
        let num = u + self;
        let den = u - self;
        let fr = num.right_div(&den).unwrap();
        let ln = fr.ln();
        (u.half()) * ln
    }

                                                     
       
                 
           
                                           
                                   
                                                        
                                                                                                                          
                                  
                                                                
           
    #[inline]
    pub fn sinh(&self) -> Self {
        (self.exp() - (-self).exp()).half()
    }

                                                        
       
                 
           
                                           
                                   
                                                        
                                                                                                                    
                                   
                                                                
           
    #[inline]
    pub fn asinh(&self) -> Self {
        let identity = Self::identity();
        (self + (identity + self.squared()).sqrt()).ln()
    }

                                                       
       
                 
           
                                           
                                   
                                                        
                                                                                                                          
                                  
                                                                
           
    #[inline]
    pub fn cosh(&self) -> Self {
        (self.exp() + (-self).exp()).half()
    }

                                                          
       
                 
           
                                           
                                   
                                                        
                                                                                                                       
                                   
                                                                
           
    #[inline]
    pub fn acosh(&self) -> Self {
        let identity = Self::identity();
        (self + (self + identity).sqrt() * (self - identity).sqrt()).ln()
    }

                                                       
       
                 
           
                                           
                                   
                                                        
                                                                                                                            
                                  
                                                                
           
    #[inline]
    pub fn tanh(&self) -> Self
    where
        N: RealField,
    {
        self.sinh().right_div(&self.cosh()).unwrap()
    }

                                                          
       
                 
           
                                           
                                   
                                                        
                                                                                                                        
                                   
                                                                
           
    #[inline]
    pub fn atanh(&self) -> Self {
        let identity = Self::identity();
        ((identity + self).ln() - (identity - self).ln()).half()
    }
}

impl<N: RealField + AbsDiffEq<Epsilon = N>> AbsDiffEq for Quaternion<N> {
    type Epsilon = N;

    #[inline]
    fn default_epsilon() -> Self::Epsilon {
        N::default_epsilon()
    }

    #[inline]
    fn abs_diff_eq(&self, other: &Self, epsilon: Self::Epsilon) -> bool {
        self.as_vector().abs_diff_eq(other.as_vector(), epsilon) ||
                                                              
        self.as_vector().iter().zip(other.as_vector().iter()).all(|(a, b)| a.abs_diff_eq(&-*b, epsilon))
    }
}

impl<N: RealField + RelativeEq<Epsilon = N>> RelativeEq for Quaternion<N> {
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
        self.as_vector().relative_eq(other.as_vector(), epsilon, max_relative) ||
                                                              
        self.as_vector().iter().zip(other.as_vector().iter()).all(|(a, b)| a.relative_eq(&-*b, epsilon, max_relative))
    }
}

impl<N: RealField + UlpsEq<Epsilon = N>> UlpsEq for Quaternion<N> {
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.as_vector().ulps_eq(other.as_vector(), epsilon, max_ulps) ||
                                                               
        self.as_vector().iter().zip(other.as_vector().iter()).all(|(a, b)| a.ulps_eq(&-*b, epsilon, max_ulps))
    }
}

impl<N: RealField + fmt::Display> fmt::Display for Quaternion<N> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(
            f,
            "Quaternion {} − ({}, {}, {})",
            self[3], self[0], self[1], self[2]
        )
    }
}

                                                            
pub type UnitQuaternion<N> = Unit<Quaternion<N>>;

impl<N: Scalar + ClosedNeg + PartialEq> PartialEq for UnitQuaternion<N> {
    #[inline]
    fn eq(&self, rhs: &Self) -> bool {
        self.coords == rhs.coords ||
                                                              
        self.coords.iter().zip(rhs.coords.iter()).all(|(a, b)| *a == -b.inlined_clone())
    }
}

impl<N: Scalar + ClosedNeg + Eq> Eq for UnitQuaternion<N> {}

impl<N: SimdRealField> Normed for Quaternion<N> {
    type Norm = N::SimdRealField;

    #[inline]
    fn norm(&self) -> N::SimdRealField {
        self.coords.norm()
    }

    #[inline]
    fn norm_squared(&self) -> N::SimdRealField {
        self.coords.norm_squared()
    }

    #[inline]
    fn scale_mut(&mut self, n: Self::Norm) {
        self.coords.scale_mut(n)
    }

    #[inline]
    fn unscale_mut(&mut self, n: Self::Norm) {
        self.coords.unscale_mut(n)
    }
}

impl<N: SimdRealField> UnitQuaternion<N>
where
    N::Element: SimdRealField,
{
                                                              
       
                 
           
                                                        
                                                                    
                                                               
                                      
           
    #[inline]
    pub fn angle(&self) -> N {
        let w = self.quaternion().scalar().simd_abs();
        self.quaternion().imag().norm().simd_atan2(w) * crate::convert(2.0f64)
    }

                                  
       
                                
       
                 
           
                                                     
                                              
                                                                            
           
    #[inline]
    pub fn quaternion(&self) -> &Quaternion<N> {
        self.as_ref()
    }

                                                      
       
                 
           
                                                        
                                                                    
                                                               
                                   
                                                                        
           
    #[inline]
    #[must_use = "Did you mean to use conjugate_mut()?"]
    pub fn conjugate(&self) -> Self {
        Self::new_unchecked(self.as_ref().conjugate())
    }

                                                  
       
                 
           
                                                        
                                                                    
                                                               
                                
                                                          
                                                          
           
    #[inline]
    #[must_use = "Did you mean to use inverse_mut()?"]
    pub fn inverse(&self) -> Self {
        self.conjugate()
    }

                                                                      
       
                 
           
                                           
                                                  
                                                                            
                                                                            
                                                                               
           
    #[inline]
    pub fn angle_to(&self, other: &Self) -> N {
        let delta = self.rotation_to(other);
        delta.angle()
    }

                                                                       
       
                                                                           
       
                 
           
                                           
                                                  
                                                                            
                                                                            
                                             
                                                                   
           
    #[inline]
    pub fn rotation_to(&self, other: &Self) -> Self {
        other / self
    }

                                                          
       
                                     
       
                 
           
                                                     
                                                                                    
                                                                                    
                                                                           
           
    #[inline]
    pub fn lerp(&self, other: &Self, t: N) -> Quaternion<N> {
        self.as_ref().lerp(other.as_ref(), t)
    }

                                                                     
       
                                                                             
       
                 
           
                                                     
                                                                                    
                                                                                    
                                                                                                           
           
    #[inline]
    pub fn nlerp(&self, other: &Self, t: N) -> Self {
        let mut res = self.lerp(other, t);
        let _ = res.normalize_mut();

        Self::new_unchecked(res)
    }

                                                                    
       
                                                                                                   
                                                                          
       
                   
       
           
                                                 
       
                                                                                          
                                                                                    
       
                                         
       
                                                                              
           
    #[inline]
    pub fn slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        self.try_slerp(other, t, N::default_epsilon())
            .expect("Quaternion slerp: ambiguous configuration.")
    }

                                                                                                  
                                                                                                   
                          
       
                   
                                                           
                                                               
                                                                      
                                                                                            
                                 
    #[inline]
    pub fn try_slerp(&self, other: &Self, t: N, epsilon: N) -> Option<Self>
    where
        N: RealField,
    {
        let coords = if self.coords.dot(&other.coords) < N::zero() {
            Unit::new_unchecked(self.coords).try_slerp(
                &Unit::new_unchecked(-other.coords),
                t,
                epsilon,
            )
        } else {
            Unit::new_unchecked(self.coords).try_slerp(
                &Unit::new_unchecked(other.coords),
                t,
                epsilon,
            )
        };

        coords.map(|q| Unit::new_unchecked(Quaternion::from(q.into_inner())))
    }

                                                               
    #[inline]
    pub fn conjugate_mut(&mut self) {
        self.as_mut_unchecked().conjugate_mut()
    }

                                                  
       
                 
           
                                           
                                                        
                                                    
                                                     
                          
                                                                                              
                                                                                              
           
    #[inline]
    pub fn inverse_mut(&mut self) {
        self.as_mut_unchecked().conjugate_mut()
    }

                                                                                    
       
                 
           
                                                        
                                                                    
                        
                                                                
                                           
       
                                  
                                                              
                                      
           
    #[inline]
    pub fn axis(&self) -> Option<Unit<Vector3<N>>>
    where
        N: RealField,
    {
        let v = if self.quaternion().scalar() >= N::zero() {
            self.as_ref().vector().clone_owned()
        } else {
            -self.as_ref().vector()
        };

        Unit::try_new(v, N::zero())
    }

                                                                                   
       
                 
           
                                           
                                                        
                                                    
                                                 
                                                                            
           
    #[inline]
    pub fn scaled_axis(&self) -> Vector3<N>
    where
        N: RealField,
    {
        if let Some(axis) = self.axis() {
            axis.into_inner() * self.angle()
        } else {
            Vector3::zero()
        }
    }

                                                                       
       
                                            
       
                 
           
                                                        
                                                                    
                        
                                                                
                                                          
       
                                  
                                                              
                                            
           
    #[inline]
    pub fn axis_angle(&self) -> Option<(Unit<Vector3<N>>, N)>
    where
        N: RealField,
    {
        self.axis().map(|axis| (axis, self.angle()))
    }

                                                
       
                                                                                            
    #[inline]
    pub fn exp(&self) -> Quaternion<N> {
        self.as_ref().exp()
    }

                                                      
       
                                                                                            
                                                                                                 
                                        
       
                 
           
                                           
                                                  
                                                    
                                               
                                                                                       
           
    #[inline]
    pub fn ln(&self) -> Quaternion<N>
    where
        N: RealField,
    {
        if let Some(v) = self.axis() {
            Quaternion::from_imag(v.into_inner() * self.angle())
        } else {
            Quaternion::zero()
        }
    }

                                                       
       
                                                                                               
                                  
       
                 
           
                                           
                                                        
                                                                    
                        
                                                                
                                
                                                                         
                                     
           
    #[inline]
    pub fn powf(&self, n: N) -> Self
    where
        N: RealField,
    {
        if let Some(v) = self.axis() {
            Self::from_axis_angle(&v, self.angle() * n)
        } else {
            Self::identity()
        }
    }

                                                           
       
                 
       
           
                                           
                       
                                                           
                                                                                            
                                         
                                                              
                                                              
                                                               
       
                                                                       
           
    #[inline]
    pub fn to_rotation_matrix(&self) -> Rotation<N, U3> {
        let i = self.as_ref()[0];
        let j = self.as_ref()[1];
        let k = self.as_ref()[2];
        let w = self.as_ref()[3];

        let ww = w * w;
        let ii = i * i;
        let jj = j * j;
        let kk = k * k;
        let ij = i * j * crate::convert(2.0f64);
        let wk = w * k * crate::convert(2.0f64);
        let wj = w * j * crate::convert(2.0f64);
        let ik = i * k * crate::convert(2.0f64);
        let jk = j * k * crate::convert(2.0f64);
        let wi = w * i * crate::convert(2.0f64);

        Rotation::from_matrix_unchecked(Matrix3::new(
            ww + ii - jj - kk,
            ij - wk,
            wj + ik,
            wk + ij,
            ww - ii + jj - kk,
            jk - wi,
            ik - wj,
            wi + jk,
            ww - ii - jj + kk,
        ))
    }

                                                                       
       
                                                               
    #[inline]
    #[deprecated(note = "This is renamed to use `.euler_angles()`.")]
    pub fn to_euler_angles(&self) -> (N, N, N)
    where
        N: RealField,
    {
        self.euler_angles()
    }

                                                                         
       
                                                               
       
                 
           
                                           
                                       
                                                                   
                                       
                                                            
                                                            
                                                            
           
    #[inline]
    pub fn euler_angles(&self) -> (N, N, N)
    where
        N: RealField,
    {
        self.to_rotation_matrix().euler_angles()
    }

                                                                                            
       
                 
       
           
                                           
                       
                                                           
                                                                                              
                                                                   
                                                                   
                                                                   
                                                                    
       
                                                                              
           
    #[inline]
    pub fn to_homogeneous(&self) -> Matrix4<N> {
        self.to_rotation_matrix().to_homogeneous()
    }

                                               
       
                                                           
       
                 
       
           
                                           
                       
                                                          
                                                                                              
                                                                                 
       
                                                                                              
           
    #[inline]
    pub fn transform_point(&self, pt: &Point3<N>) -> Point3<N> {
        self * pt
    }

                                                
       
                                                          
       
                 
       
           
                                           
                       
                                                  
                                                                                              
                                                                                    
       
                                                                                                
           
    #[inline]
    pub fn transform_vector(&self, v: &Vector3<N>) -> Vector3<N> {
        self * v
    }

                                                                          
                                                                       
              
       
                 
       
           
                                           
                       
                                                          
                                                                                              
                                                                                         
       
                                                                                              
           
    #[inline]
    pub fn inverse_transform_point(&self, pt: &Point3<N>) -> Point3<N> {
                                                                                                  
                                                        
        self.inverse() * pt
    }

                                                                           
                                                                       
               
       
                 
       
           
                                           
                       
                                                  
                                                                                              
                                                                                            
       
                                                                                                
           
    #[inline]
    pub fn inverse_transform_vector(&self, v: &Vector3<N>) -> Vector3<N> {
        self.inverse() * v
    }

                                                                           
                                                                       
               
       
                 
       
           
                                           
                       
                                                  
                                                                                              
                                                                                       
       
                                                                                      
           
    #[inline]
    pub fn inverse_transform_unit_vector(&self, v: &Unit<Vector3<N>>) -> Unit<Vector3<N>> {
        self.inverse() * v
    }

                                                                                                  
       
                                                                                                
    #[inline]
    pub fn append_axisangle_linearized(&self, axisangle: &Vector3<N>) -> Self {
        let half: N = crate::convert(0.5);
        let q1 = self.into_inner();
        let q2 = Quaternion::from_imag(axisangle * half);
        Unit::new_normalize(q1 + q2 * q1)
    }
}

impl<N: RealField> Default for UnitQuaternion<N> {
    fn default() -> Self {
        Self::identity()
    }
}

impl<N: RealField + fmt::Display> fmt::Display for UnitQuaternion<N> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        if let Some(axis) = self.axis() {
            let axis = axis.into_inner();
            write!(
                f,
                "UnitQuaternion angle: {} − axis: ({}, {}, {})",
                self.angle(),
                axis[0],
                axis[1],
                axis[2]
            )
        } else {
            write!(
                f,
                "UnitQuaternion angle: {} − axis: (undefined)",
                self.angle()
            )
        }
    }
}

impl<N: RealField + AbsDiffEq<Epsilon = N>> AbsDiffEq for UnitQuaternion<N> {
    type Epsilon = N;

    #[inline]
    fn default_epsilon() -> Self::Epsilon {
        N::default_epsilon()
    }

    #[inline]
    fn abs_diff_eq(&self, other: &Self, epsilon: Self::Epsilon) -> bool {
        self.as_ref().abs_diff_eq(other.as_ref(), epsilon)
    }
}

impl<N: RealField + RelativeEq<Epsilon = N>> RelativeEq for UnitQuaternion<N> {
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
        self.as_ref()
            .relative_eq(other.as_ref(), epsilon, max_relative)
    }
}

impl<N: RealField + UlpsEq<Epsilon = N>> UlpsEq for UnitQuaternion<N> {
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.as_ref().ulps_eq(other.as_ref(), epsilon, max_ulps)
    }
}
