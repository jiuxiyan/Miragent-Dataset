use crate::{
    DualQuaternion, Isometry3, Quaternion, Scalar, SimdRealField, Translation3, UnitDualQuaternion,
    UnitQuaternion,
};
use num::{One, Zero};
#[cfg(feature = "arbitrary")]
use quickcheck::{Arbitrary, Gen};

impl<N: Scalar> DualQuaternion<N> {
                                                                               
       
                 
           
                                                     
                                                      
                                                        
       
                                                                
                                   
           
    #[inline]
    pub fn from_real_and_dual(real: Quaternion<N>, dual: Quaternion<N>) -> Self {
        Self { real, dual }
    }

                                                    
       
                 
       
           
                                                     
       
                                             
                                                     
                                         
                                        
          
       
                                   
                                   
           
    #[inline]
    pub fn identity() -> Self
    where
        N: SimdRealField,
    {
        Self::from_real_and_dual(
            Quaternion::from_real(N::one()),
            Quaternion::from_real(N::zero()),
        )
    }
}

impl<N: SimdRealField> DualQuaternion<N>
where
    N::Element: SimdRealField,
{
                                                                              
                  
       
                 
           
                                                     
                                                      
       
                                                
                                   
                                   
           
    #[inline]
    pub fn from_real(real: Quaternion<N>) -> Self {
        Self {
            real,
            dual: Quaternion::zero(),
        }
    }
}

impl<N: SimdRealField> One for DualQuaternion<N>
where
    N::Element: SimdRealField,
{
    #[inline]
    fn one() -> Self {
        Self::identity()
    }
}

impl<N: SimdRealField> Zero for DualQuaternion<N>
where
    N::Element: SimdRealField,
{
    #[inline]
    fn zero() -> Self {
        DualQuaternion::from_real_and_dual(Quaternion::zero(), Quaternion::zero())
    }

    #[inline]
    fn is_zero(&self) -> bool {
        self.real.is_zero() && self.dual.is_zero()
    }
}

#[cfg(feature = "arbitrary")]
impl<N> Arbitrary for DualQuaternion<N>
where
    N: SimdRealField + Arbitrary + Send,
    N::Element: SimdRealField,
{
    #[inline]
    fn arbitrary(rng: &mut Gen) -> Self {
        Self::from_real_and_dual(Arbitrary::arbitrary(rng), Arbitrary::arbitrary(rng))
    }
}

impl<N: SimdRealField> UnitDualQuaternion<N> {
                                                                               
                                                   
       
           
                                                                              
                                                   
                                                 
       
                                         
                                           
           
    #[inline]
    pub fn identity() -> Self {
        Self::new_unchecked(DualQuaternion::identity())
    }
}

impl<N: SimdRealField> UnitDualQuaternion<N>
where
    N::Element: SimdRealField,
{
                                                                             
                                                                         
       
           
                                           
                                                                              
                                                
                                               
                                                                                    
          
                                               
       
                                                                                      
           
    #[inline]
    pub fn from_parts(translation: Translation3<N>, rotation: UnitQuaternion<N>) -> Self {
        let half: N = crate::convert(0.5f64);
        UnitDualQuaternion::new_unchecked(DualQuaternion {
            real: rotation.clone().into_inner(),
            dual: Quaternion::from_parts(N::zero(), translation.vector)
                * rotation.clone().into_inner()
                * half,
        })
    }

                                                                                  
                                       
       
           
                                           
                                                                                         
                                        
                                               
                                                                                    
          
                                                         
                                               
       
                                                                       
           
    #[inline]
    pub fn from_isometry(isometry: &Isometry3<N>) -> Self {
        UnitDualQuaternion::from_parts(isometry.translation, isometry.rotation)
    }

                                                                  
       
                 
           
                                           
                                                                         
                                                    
                                                   
       
                                                        
                                                                            
                                                 
           
    #[inline]
    pub fn from_rotation(rotation: UnitQuaternion<N>) -> Self {
        Self::new_unchecked(DualQuaternion::from_real(rotation.into_inner()))
    }
}

impl<N: SimdRealField> One for UnitDualQuaternion<N>
where
    N::Element: SimdRealField,
{
    #[inline]
    fn one() -> Self {
        Self::identity()
    }
}

#[cfg(feature = "arbitrary")]
impl<N> Arbitrary for UnitDualQuaternion<N>
where
    N: SimdRealField + Arbitrary + Send,
    N::Element: SimdRealField,
{
    #[inline]
    fn arbitrary(rng: &mut Gen) -> Self {
        Self::new_normalize(Arbitrary::arbitrary(rng))
    }
}
