use approx::{AbsDiffEq, RelativeEq, UlpsEq};
use std::fmt;
use std::hash;
#[cfg(feature = "abomonation-serialize")]
use std::io::{Result as IOResult, Write};

#[cfg(feature = "serde-serialize")]
use serde::{Deserialize, Serialize};

#[cfg(feature = "abomonation-serialize")]
use abomonation::Abomonation;

use simba::scalar::{RealField, SubsetOf};
use simba::simd::SimdRealField;

use crate::base::allocator::Allocator;
use crate::base::dimension::{DimName, DimNameAdd, DimNameSum, U1};
use crate::base::storage::Owned;
use crate::base::{DefaultAllocator, MatrixN, Scalar, Unit, VectorN};
use crate::geometry::{AbstractRotation, Point, Translation};

                                                                                             
   
                                                                       
                                                                 
                                 
                                                                      
                                                                                                                     
                                 
                                                                      
                                                                                                                           
   
                                                                                                               
                                                                                     
                                                                                                    
                                                                                                    
              
   
                  
                                                                                                                                                                     
                                                                                                                                                                       
                                                                                                                                                                                   
                                                                                                                                           
   
                                    
                                                                                                      
                                                                                                     
   
                                                                                                                                                                        
                                                                                                                                                               
                                                                                       
   
                            
                                                                                                        
   
#[repr(C)]
#[derive(Debug)]
#[cfg_attr(feature = "serde-serialize", derive(Serialize, Deserialize))]
#[cfg_attr(
    feature = "serde-serialize",
    serde(bound(serialize = "R: Serialize,
                     DefaultAllocator: Allocator<N, D>,
                     Owned<N, D>: Serialize"))
)]
#[cfg_attr(
    feature = "serde-serialize",
    serde(bound(deserialize = "R: Deserialize<'de>,
                       DefaultAllocator: Allocator<N, D>,
                       Owned<N, D>: Deserialize<'de>"))
)]
pub struct Isometry<N: Scalar, D: DimName, R>
where
    DefaultAllocator: Allocator<N, D>,
{
                                                  
    pub rotation: R,
                                                     
    pub translation: Translation<N, D>,
}

#[cfg(feature = "abomonation-serialize")]
impl<N, D, R> Abomonation for Isometry<N, D, R>
where
    N: SimdRealField,
    D: DimName,
    R: Abomonation,
    Translation<N, D>: Abomonation,
    DefaultAllocator: Allocator<N, D>,
{
    unsafe fn entomb<W: Write>(&self, writer: &mut W) -> IOResult<()> {
        self.rotation.entomb(writer)?;
        self.translation.entomb(writer)
    }

    fn extent(&self) -> usize {
        self.rotation.extent() + self.translation.extent()
    }

    unsafe fn exhume<'a, 'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]> {
        self.rotation
            .exhume(bytes)
            .and_then(|bytes| self.translation.exhume(bytes))
    }
}

impl<N: Scalar + hash::Hash, D: DimName + hash::Hash, R: hash::Hash> hash::Hash
    for Isometry<N, D, R>
where
    DefaultAllocator: Allocator<N, D>,
    Owned<N, D>: hash::Hash,
{
    fn hash<H: hash::Hasher>(&self, state: &mut H) {
        self.translation.hash(state);
        self.rotation.hash(state);
    }
}

impl<N: Scalar + Copy, D: DimName + Copy, R: Copy> Copy for Isometry<N, D, R>
where
    DefaultAllocator: Allocator<N, D>,
    Owned<N, D>: Copy,
{
}

impl<N: Scalar, D: DimName, R: Clone> Clone for Isometry<N, D, R>
where
    DefaultAllocator: Allocator<N, D>,
{
    #[inline]
    fn clone(&self) -> Self {
        Self {
            rotation: self.rotation.clone(),
            translation: self.translation.clone(),
        }
    }
}
                                             
impl<N: Scalar, D: DimName, R: AbstractRotation<N, D>> Isometry<N, D, R>
where
    DefaultAllocator: Allocator<N, D>,
{
                                                                           
       
                 
       
           
                                           
                       
                                                                                   
                                                   
                                                                                   
                                                  
       
                                                                                                             
           
    #[inline]
    pub fn from_parts(translation: Translation<N, D>, rotation: R) -> Self {
        Self {
            rotation,
            translation,
        }
    }
}

                                        
impl<N: SimdRealField, D: DimName, R: AbstractRotation<N, D>> Isometry<N, D, R>
where
    N::Element: SimdRealField,
    DefaultAllocator: Allocator<N, D>,
{
                       
       
                 
       
           
                       
                                                     
                                                                                 
                                
                                       
       
                                         
           
    #[inline]
    #[must_use = "Did you mean to use inverse_mut()?"]
    pub fn inverse(&self) -> Self {
        let mut res = self.clone();
        res.inverse_mut();
        res
    }

                                
       
                 
       
           
                       
                                                     
                                                                                     
                                       
                                      
                          
       
                                             
           
    #[inline]
    pub fn inverse_mut(&mut self) {
        self.rotation.inverse_mut();
        self.translation.inverse_mut();
        self.translation.vector = self.rotation.transform_vector(&self.translation.vector);
    }

                                                                
       
                 
       
           
                       
                                                     
                                                                                      
                                                                                        
       
                                                               
           
    #[inline]
    pub fn inv_mul(&self, rhs: &Isometry<N, D, R>) -> Self {
        let inv_rot1 = self.rotation.inverse();
        let tr_12 = rhs.translation.vector.clone() - self.translation.vector.clone();
        Isometry::from_parts(
            inv_rot1.transform_vector(&tr_12).into(),
            inv_rot1 * rhs.rotation.clone(),
        )
    }

                                                         
       
                 
       
           
                       
                                                           
                                                                                     
                                              
                                     
                                         
       
                                                                 
           
    #[inline]
    pub fn append_translation_mut(&mut self, t: &Translation<N, D>) {
        self.translation.vector += &t.vector
    }

                                                      
       
                 
       
           
                                           
                       
                                                                        
                                                                                    
                                                          
                                     
                                      
       
                                                                                                                         
           
    #[inline]
    pub fn append_rotation_mut(&mut self, r: &R) {
        self.rotation = r.clone() * self.rotation.clone();
        self.translation.vector = r.transform_vector(&self.translation.vector);
    }

                                                                                                
                           
       
                 
       
           
                                           
                       
                                                                                
                                                                                     
                                                           
                                       
                                                     
       
                                                                                
           
    #[inline]
    pub fn append_rotation_wrt_point_mut(&mut self, r: &R, p: &Point<N, D>) {
        self.translation.vector -= &p.coords;
        self.append_rotation_mut(r);
        self.translation.vector += &p.coords;
    }

                                                                                    
                           
       
                 
       
           
                       
                                                                                
                                                                                     
                                                           
                                                 
       
                                                        
                                                                   
                                                                    
           
    #[inline]
    pub fn append_rotation_wrt_center_mut(&mut self, r: &R) {
        self.rotation = r.clone() * self.rotation.clone();
    }
}

                                           
impl<N: SimdRealField, D: DimName, R: AbstractRotation<N, D>> Isometry<N, D, R>
where
    N::Element: SimdRealField,
    DefaultAllocator: Allocator<N, D>,
{
                                                   
       
                                                           
       
                 
       
           
                                           
                       
                                                                                   
                                                   
                                                                                          
                                                  
       
                                                                                 
                                                                                             
           
    #[inline]
    pub fn transform_point(&self, pt: &Point<N, D>) -> Point<N, D> {
        self * pt
    }

                                                                             
                                  
       
                                                          
       
                 
       
           
                                           
                       
                                                                           
                                                   
                                                                                          
                                                  
       
                                                                                   
                                                                                               
           
    #[inline]
    pub fn transform_vector(&self, v: &VectorN<N, D>) -> VectorN<N, D> {
        self * v
    }

                                                                              
                                                                          
                               
       
                 
       
           
                                           
                       
                                                                                   
                                                   
                                                                                          
                                                  
       
                                                                                         
                                                                                             
           
    #[inline]
    pub fn inverse_transform_point(&self, pt: &Point<N, D>) -> Point<N, D> {
        self.rotation
            .inverse_transform_point(&(pt - &self.translation.vector))
    }

                                                                                
                                                          
                                                                          
                               
       
                 
       
           
                                           
                       
                                                                           
                                                   
                                                                                          
                                                  
       
                                                                                           
                                                                                               
           
    #[inline]
    pub fn inverse_transform_vector(&self, v: &VectorN<N, D>) -> VectorN<N, D> {
        self.rotation.inverse_transform_vector(v)
    }

                                                                                     
                                                          
                                                                          
                               
       
                 
       
           
                                           
                       
                                                                           
                                                   
                                                                                          
                                                  
       
                                                                                      
                                                                                     
           
    #[inline]
    pub fn inverse_transform_unit_vector(&self, v: &Unit<VectorN<N, D>>) -> Unit<VectorN<N, D>> {
        self.rotation.inverse_transform_unit_vector(v)
    }
}

                                                                                                   
                                                                               
                                                                                            
                                                                     
                            
impl<N: SimdRealField, D: DimName, R> Isometry<N, D, R>
where
    DefaultAllocator: Allocator<N, D>,
{
                                                                                     
       
                                               
       
                 
       
           
                                           
                       
                                                      
                                                                                   
                                                               
                                                               
                                                               
       
                                                                              
           
    #[inline]
    pub fn to_homogeneous(&self) -> MatrixN<N, DimNameSum<D, U1>>
    where
        D: DimNameAdd<U1>,
        R: SubsetOf<MatrixN<N, DimNameSum<D, U1>>>,
        DefaultAllocator: Allocator<N, DimNameSum<D, U1>, DimNameSum<D, U1>>,
    {
        let mut res: MatrixN<N, _> = crate::convert_ref(&self.rotation);
        res.fixed_slice_mut::<D, U1>(0, D::dim())
            .copy_from(&self.translation.vector);

        res
    }

                                                                                     
       
                                                    
       
                 
       
           
                                           
                       
                                                      
                                                                                   
                                                               
                                                               
                                                               
       
                                                                         
           
    #[inline]
    pub fn to_matrix(&self) -> MatrixN<N, DimNameSum<D, U1>>
    where
        D: DimNameAdd<U1>,
        R: SubsetOf<MatrixN<N, DimNameSum<D, U1>>>,
        DefaultAllocator: Allocator<N, DimNameSum<D, U1>, DimNameSum<D, U1>>,
    {
        self.to_homogeneous()
    }
}

impl<N: SimdRealField, D: DimName, R> Eq for Isometry<N, D, R>
where
    R: AbstractRotation<N, D> + Eq,
    DefaultAllocator: Allocator<N, D>,
{
}

impl<N: SimdRealField, D: DimName, R> PartialEq for Isometry<N, D, R>
where
    R: AbstractRotation<N, D> + PartialEq,
    DefaultAllocator: Allocator<N, D>,
{
    #[inline]
    fn eq(&self, right: &Self) -> bool {
        self.translation == right.translation && self.rotation == right.rotation
    }
}

impl<N: RealField, D: DimName, R> AbsDiffEq for Isometry<N, D, R>
where
    R: AbstractRotation<N, D> + AbsDiffEq<Epsilon = N::Epsilon>,
    DefaultAllocator: Allocator<N, D>,
    N::Epsilon: Copy,
{
    type Epsilon = N::Epsilon;

    #[inline]
    fn default_epsilon() -> Self::Epsilon {
        N::default_epsilon()
    }

    #[inline]
    fn abs_diff_eq(&self, other: &Self, epsilon: Self::Epsilon) -> bool {
        self.translation.abs_diff_eq(&other.translation, epsilon)
            && self.rotation.abs_diff_eq(&other.rotation, epsilon)
    }
}

impl<N: RealField, D: DimName, R> RelativeEq for Isometry<N, D, R>
where
    R: AbstractRotation<N, D> + RelativeEq<Epsilon = N::Epsilon>,
    DefaultAllocator: Allocator<N, D>,
    N::Epsilon: Copy,
{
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
        self.translation
            .relative_eq(&other.translation, epsilon, max_relative)
            && self
                .rotation
                .relative_eq(&other.rotation, epsilon, max_relative)
    }
}

impl<N: RealField, D: DimName, R> UlpsEq for Isometry<N, D, R>
where
    R: AbstractRotation<N, D> + UlpsEq<Epsilon = N::Epsilon>,
    DefaultAllocator: Allocator<N, D>,
    N::Epsilon: Copy,
{
    #[inline]
    fn default_max_ulps() -> u32 {
        N::default_max_ulps()
    }

    #[inline]
    fn ulps_eq(&self, other: &Self, epsilon: Self::Epsilon, max_ulps: u32) -> bool {
        self.translation
            .ulps_eq(&other.translation, epsilon, max_ulps)
            && self.rotation.ulps_eq(&other.rotation, epsilon, max_ulps)
    }
}

  
  
          
  
   
impl<N: RealField + fmt::Display, D: DimName, R> fmt::Display for Isometry<N, D, R>
where
    R: fmt::Display,
    DefaultAllocator: Allocator<N, D> + Allocator<usize, D>,
{
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let precision = f.precision().unwrap_or(3);

        writeln!(f, "Isometry {{")?;
        write!(f, "{:.*}", precision, self.translation)?;
        write!(f, "{:.*}", precision, self.rotation)?;
        writeln!(f, "}}")
    }
}
