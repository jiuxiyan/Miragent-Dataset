use crate::{
    Isometry3, Matrix4, Normed, Point3, Quaternion, Scalar, SimdRealField, Translation3, Unit,
    UnitQuaternion, Vector3, VectorN, Zero, U8,
};
use approx::{AbsDiffEq, RelativeEq, UlpsEq};
#[cfg(feature = "serde-serialize")]
use serde::{Deserialize, Deserializer, Serialize, Serializer};
use std::fmt;

use simba::scalar::{ClosedNeg, RealField};

                      
   
              
   
                                                     
                                                                         
   
       
                                                 
   
                                                   
                                                   
   
                                                            
                           
                           
   
                           
                           
       
   
         
                                                                        
                                                                               
                                                        
#[repr(C)]
#[derive(Debug, Eq, PartialEq, Copy, Clone)]
pub struct DualQuaternion<N: Scalar> {
                                            
    pub real: Quaternion<N>,
                                            
    pub dual: Quaternion<N>,
}

impl<N: Scalar + Zero> Default for DualQuaternion<N> {
    fn default() -> Self {
        Self {
            real: Quaternion::default(),
            dual: Quaternion::default(),
        }
    }
}

impl<N: SimdRealField> DualQuaternion<N>
where
    N::Element: SimdRealField,
{
                                   
       
                 
           
                                           
                                                     
                                                       
                                                       
                                                                
       
                                           
       
                                                     
           
    #[inline]
    #[must_use = "Did you mean to use normalize_mut()?"]
    pub fn normalize(&self) -> Self {
        let real_norm = self.real.norm();

        Self::from_real_and_dual(self.real / real_norm, self.dual / real_norm)
    }

                                   
       
                 
           
                                           
                                                     
                                                       
                                                       
                                                                    
       
                           
       
                                          
           
    #[inline]
    pub fn normalize_mut(&mut self) -> N {
        let real_norm = self.real.norm();
        self.real /= real_norm;
        self.dual /= real_norm;
        real_norm
    }

                                                                          
                                      
       
                 
           
                                                     
                                                       
                                                       
                                                                
       
                                  
                                                                                   
                                    
                                                                                   
                                    
           
    #[inline]
    #[must_use = "Did you mean to use conjugate_mut()?"]
    pub fn conjugate(&self) -> Self {
        Self::from_real_and_dual(self.real.conjugate(), self.dual.conjugate())
    }

                                                  
       
                 
           
                                                     
                                                       
                                                       
                                                                    
       
                           
                                                                             
                                  
                                                                             
                                  
           
    #[inline]
    pub fn conjugate_mut(&mut self) {
        self.real.conjugate_mut();
        self.dual.conjugate_mut();
    }

                                                       
       
                 
           
                                           
                                                     
                                                       
                                                       
                                                                
                                       
       
                                   
                                                                               
       
                             
                                                       
                                                                
                                       
       
                                   
           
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
    pub fn try_inverse_mut(&mut self) -> bool
    where
        N: RealField,
    {
        let inverted = self.real.try_inverse_mut();
        if inverted {
            self.dual = -self.real * self.dual * self.real;
            true
        } else {
            false
        }
    }

                                                          
       
                                              
       
                 
           
                                                     
                                                     
                                                
                                               
          
                                                     
                                                
                                               
          
                                                                            
                                                  
                                               
           
           
    #[inline]
    pub fn lerp(&self, other: &Self, t: N) -> Self {
        self * (N::one() - t) + other * t
    }
}

#[cfg(feature = "serde-serialize")]
impl<N: SimdRealField> Serialize for DualQuaternion<N>
where
    N: Serialize,
{
    fn serialize<S>(&self, serializer: S) -> Result<<S as Serializer>::Ok, <S as Serializer>::Error>
    where
        S: Serializer,
    {
        self.as_ref().serialize(serializer)
    }
}

#[cfg(feature = "serde-serialize")]
impl<'a, N: SimdRealField> Deserialize<'a> for DualQuaternion<N>
where
    N: Deserialize<'a>,
{
    fn deserialize<Des>(deserializer: Des) -> Result<Self, Des::Error>
    where
        Des: Deserializer<'a>,
    {
        type Dq<N> = [N; 8];

        let dq: Dq<N> = Dq::<N>::deserialize(deserializer)?;

        Ok(Self {
            real: Quaternion::new(dq[3], dq[0], dq[1], dq[2]),
            dual: Quaternion::new(dq[7], dq[4], dq[5], dq[6]),
        })
    }
}

impl<N: RealField> DualQuaternion<N> {
    fn to_vector(&self) -> VectorN<N, U8> {
        self.as_ref().clone().into()
    }
}

impl<N: RealField + AbsDiffEq<Epsilon = N>> AbsDiffEq for DualQuaternion<N> {
    type Epsilon = N;

    #[inline]
    fn default_epsilon() -> Self::Epsilon {
        N::default_epsilon()
    }

    #[inline]
    fn abs_diff_eq(&self, other: &Self, epsilon: Self::Epsilon) -> bool {
        self.to_vector().abs_diff_eq(&other.to_vector(), epsilon) ||
                                                              
        self.to_vector().iter().zip(other.to_vector().iter()).all(|(a, b)| a.abs_diff_eq(&-*b, epsilon))
    }
}

impl<N: RealField + RelativeEq<Epsilon = N>> RelativeEq for DualQuaternion<N> {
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
        self.to_vector().relative_eq(&other.to_vector(), epsilon, max_relative) ||
                                                              
        self.to_vector().iter().zip(other.to_vector().iter()).all(|(a, b)| a.relative_eq(&-*b, epsilon, max_relative))
    }
}

impl<N: RealField + UlpsEq<Epsilon = N>> UlpsEq for DualQuaternion<N> {
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.to_vector().ulps_eq(&other.to_vector(), epsilon, max_ulps) ||
                                                               
        self.to_vector().iter().zip(other.to_vector().iter()).all(|(a, b)| a.ulps_eq(&-*b, epsilon, max_ulps))
    }
}

                                                                                      
pub type UnitDualQuaternion<N> = Unit<DualQuaternion<N>>;

impl<N: Scalar + ClosedNeg + PartialEq + SimdRealField> PartialEq for UnitDualQuaternion<N> {
    #[inline]
    fn eq(&self, rhs: &Self) -> bool {
        self.as_ref().eq(rhs.as_ref())
    }
}

impl<N: Scalar + ClosedNeg + Eq + SimdRealField> Eq for UnitDualQuaternion<N> {}

impl<N: SimdRealField> Normed for DualQuaternion<N> {
    type Norm = N::SimdRealField;

    #[inline]
    fn norm(&self) -> N::SimdRealField {
        self.real.norm()
    }

    #[inline]
    fn norm_squared(&self) -> N::SimdRealField {
        self.real.norm_squared()
    }

    #[inline]
    fn scale_mut(&mut self, n: Self::Norm) {
        self.real.scale_mut(n);
        self.dual.scale_mut(n);
    }

    #[inline]
    fn unscale_mut(&mut self, n: Self::Norm) {
        self.real.unscale_mut(n);
        self.dual.unscale_mut(n);
    }
}

impl<N: SimdRealField> UnitDualQuaternion<N>
where
    N::Element: SimdRealField,
{
                                       
       
                                
       
                 
           
                                                                         
                                                
                                                                             
                                                
                                               
           
           
    #[inline]
    pub fn dual_quaternion(&self) -> &DualQuaternion<N> {
        self.as_ref()
    }

                                                      
       
                 
           
                                                                         
                                                     
                                                     
                                                     
                                                      
          
                                    
                                                     
                                                     
           
    #[inline]
    #[must_use = "Did you mean to use conjugate_mut()?"]
    pub fn conjugate(&self) -> Self {
        Self::new_unchecked(self.as_ref().conjugate())
    }

                                                               
       
                 
           
                                                                         
                                                     
                                                     
                                                     
                                                      
          
                                    
                             
                                                                       
                                                                       
           
    #[inline]
    pub fn conjugate_mut(&mut self) {
        self.as_mut_unchecked().conjugate_mut()
    }

                                                       
       
                 
           
                                           
                                                                         
                                                     
                                                     
                                                                                                 
                                 
                                                                                          
                                                                                          
           
    #[inline]
    #[must_use = "Did you mean to use inverse_mut()?"]
    pub fn inverse(&self) -> Self {
        let real = Unit::new_unchecked(self.as_ref().real)
            .inverse()
            .into_inner();
        let dual = -real * self.as_ref().dual * real;
        UnitDualQuaternion::new_unchecked(DualQuaternion { real, dual })
    }

                                                                
       
                 
           
                                           
                                                                         
                                                     
                                                     
                                                                                                 
                                   
                          
                                                                                          
                                                                                          
           
    #[inline]
    #[must_use = "Did you mean to use inverse_mut()?"]
    pub fn inverse_mut(&mut self) {
        let quat = self.as_mut_unchecked();
        quat.real = Unit::new_unchecked(quat.real).inverse().into_inner();
        quat.dual = -quat.real * quat.dual * quat.real;
    }

                                                                            
       
                                                                           
       
                 
           
                                           
                                                                         
                                                     
                                                     
                                                                                                
                                                                                                
                                          
                                                                
           
    #[inline]
    pub fn isometry_to(&self, other: &Self) -> Self {
        other / self
    }

                                                               
       
                                     
       
                 
           
                                           
                                                                         
                                                                                       
                                                
                                               
           
                                                                                       
                                                
                                               
           
                            
                                                                   
                                              
                                                   
                                                          
                                                           
                 
              
                            
          
           
    #[inline]
    pub fn lerp(&self, other: &Self, t: N) -> DualQuaternion<N> {
        self.as_ref().lerp(other.as_ref(), t)
    }

                                                                     
       
                                                                             
       
                 
           
                                           
                                                                         
                                                                                       
                                                
                                               
           
                                                                                       
                                                
                                               
           
                                                                                    
                                               
                                                    
                                                   
             
                             
           
    #[inline]
    pub fn nlerp(&self, other: &Self, t: N) -> Self {
        let mut res = self.lerp(other, t);
        let _ = res.normalize_mut();

        Self::new_unchecked(res)
    }

                                                                               
                                                       
       
                                                                                                   
                                                                           
       
                 
           
                                           
                                                                                      
       
                                                 
                                               
                                                                                     
          
       
                                                 
                                               
                                                                               
          
       
                                             
       
                            
                                                                                         
          
                                                                              
    #[inline]
    pub fn sclerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        self.try_sclerp(other, t, N::default_epsilon())
            .expect("DualQuaternion sclerp: ambiguous configuration.")
    }

                                                                                              
                                                                                                   
                          
       
                   
                                                           
                                                               
                                                                      
                                                                                            
                                 
    #[inline]
    pub fn try_sclerp(&self, other: &Self, t: N, epsilon: N) -> Option<Self>
    where
        N: RealField,
    {
        let two = N::one() + N::one();
        let half = N::one() / two;

                                                                    
                         
        let other = {
            let dot_product = self.as_ref().real.coords.dot(&other.as_ref().real.coords);
            if dot_product < N::zero() {
                -other.clone()
            } else {
                other.clone()
            }
        };

        let difference = self.as_ref().conjugate() * other.as_ref();
        let norm_squared = difference.real.vector().norm_squared();
        if relative_eq!(norm_squared, N::zero(), epsilon = epsilon) {
            return None;
        }

        let inverse_norm_squared = N::one() / norm_squared;
        let inverse_norm = inverse_norm_squared.sqrt();

        let mut angle = two * difference.real.scalar().acos();
        let mut pitch = -two * difference.dual.scalar() * inverse_norm;
        let direction = difference.real.vector() * inverse_norm;
        let moment = (difference.dual.vector()
            - direction * (pitch * difference.real.scalar() * half))
            * inverse_norm;

        angle *= t;
        pitch *= t;

        let sin = (half * angle).sin();
        let cos = (half * angle).cos();
        let real = Quaternion::from_parts(cos, direction * sin);
        let dual = Quaternion::from_parts(
            -pitch * half * sin,
            moment * sin + direction * (pitch * half * cos),
        );

        Some(
            self * UnitDualQuaternion::new_unchecked(DualQuaternion::from_real_and_dual(
                real, dual,
            )),
        )
    }

                                                              
       
           
                                           
                                                                      
                                                
                                               
                                                                                    
          
       
                            
                                                                                
          
           
    #[inline]
    pub fn rotation(&self) -> UnitQuaternion<N> {
        Unit::new_unchecked(self.as_ref().real)
    }

                                                                 
       
           
                                           
                                                                      
                                                
                                               
                                                                                    
          
       
                            
                                                                                  
          
           
    #[inline]
    pub fn translation(&self) -> Translation3<N> {
        let two = N::one() + N::one();
        Translation3::from(
            ((self.as_ref().dual * self.as_ref().real.conjugate()) * two)
                .vector()
                .into_owned(),
        )
    }

                                                          
       
           
                                           
                                                                      
                                                                                         
                                                      
                                                
                               
                    
          
                                   
       
                                                                                          
                                                                                   
           
    #[inline]
    pub fn to_isometry(&self) -> Isometry3<N> {
        Isometry3::from_parts(self.translation(), self.rotation())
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
}

impl<N: SimdRealField + RealField> UnitDualQuaternion<N>
where
    N::Element: SimdRealField,
{
                                                                     
                                                              
       
           
                                           
                                                                               
                                                
                                               
                                                                                            
          
                                                                   
                                                                   
                                                                   
                                                                    
       
                                                                             
           
    #[inline]
    pub fn to_homogeneous(&self) -> Matrix4<N> {
        self.to_isometry().to_homogeneous()
    }
}

impl<N: RealField> Default for UnitDualQuaternion<N> {
    fn default() -> Self {
        Self::identity()
    }
}

impl<N: RealField + fmt::Display> fmt::Display for UnitDualQuaternion<N> {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        if let Some(axis) = self.rotation().axis() {
            let axis = axis.into_inner();
            write!(
                f,
                "UnitDualQuaternion translation: {} − angle: {} − axis: ({}, {}, {})",
                self.translation().vector,
                self.rotation().angle(),
                axis[0],
                axis[1],
                axis[2]
            )
        } else {
            write!(
                f,
                "UnitDualQuaternion translation: {} − angle: {} − axis: (undefined)",
                self.translation().vector,
                self.rotation().angle()
            )
        }
    }
}

impl<N: RealField + AbsDiffEq<Epsilon = N>> AbsDiffEq for UnitDualQuaternion<N> {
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

impl<N: RealField + RelativeEq<Epsilon = N>> RelativeEq for UnitDualQuaternion<N> {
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

impl<N: RealField + UlpsEq<Epsilon = N>> UlpsEq for UnitDualQuaternion<N> {
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.as_ref().ulps_eq(other.as_ref(), epsilon, max_ulps)
    }
}
