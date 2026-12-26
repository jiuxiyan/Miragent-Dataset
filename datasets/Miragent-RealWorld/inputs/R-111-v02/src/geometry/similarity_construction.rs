#[cfg(feature = "arbitrary")]
use crate::base::storage::Owned;
#[cfg(feature = "arbitrary")]
use quickcheck::{Arbitrary, Gen};

use num::One;
use rand::distributions::{Distribution, Standard};
use rand::Rng;

use simba::scalar::RealField;
use simba::simd::SimdRealField;

use crate::base::allocator::Allocator;
use crate::base::dimension::{DimName, U2, U3};
use crate::base::{DefaultAllocator, Vector2, Vector3};

use crate::geometry::{
    AbstractRotation, Isometry, Point, Point3, Rotation2, Rotation3, Similarity, Translation,
    UnitComplex, UnitQuaternion,
};

impl<N: SimdRealField, D: DimName, R> Similarity<N, D, R>
where
    N::Element: SimdRealField,
    R: AbstractRotation<N, D>,
    DefaultAllocator: Allocator<N, D>,
{
                                          
       
                 
       
           
                                                                   
       
                                          
                                       
                                 
       
                                          
                                            
                                 
           
    #[inline]
    pub fn identity() -> Self {
        Self::from_isometry(Isometry::identity(), N::one())
    }
}

impl<N: SimdRealField, D: DimName, R> One for Similarity<N, D, R>
where
    N::Element: SimdRealField,
    R: AbstractRotation<N, D>,
    DefaultAllocator: Allocator<N, D>,
{
                                          
    #[inline]
    fn one() -> Self {
        Self::identity()
    }
}

impl<N: RealField, D: DimName, R> Distribution<Similarity<N, D, R>> for Standard
where
    R: AbstractRotation<N, D>,
    DefaultAllocator: Allocator<N, D>,
    Standard: Distribution<N> + Distribution<R>,
{
    #[inline]
    fn sample<'a, G: Rng + ?Sized>(&self, rng: &mut G) -> Similarity<N, D, R> {
        let mut s = rng.gen();
        while relative_eq!(s, N::zero()) {
            s = rng.gen()
        }

        Similarity::from_isometry(rng.gen(), s)
    }
}

impl<N: SimdRealField, D: DimName, R> Similarity<N, D, R>
where
    N::Element: SimdRealField,
    R: AbstractRotation<N, D>,
    DefaultAllocator: Allocator<N, D>,
{
                                                                                                   
                                               
       
                 
       
           
                                           
                       
                                                           
                                                           
                                       
                                                                
       
                                                                                                   
           
    #[inline]
    pub fn rotation_wrt_point(r: R, p: Point<N, D>, scaling: N) -> Self {
        let shift = r.transform_vector(&-&p.coords);
        Self::from_parts(Translation::from(shift + p.coords), r, scaling)
    }
}

#[cfg(feature = "arbitrary")]
impl<N, D: DimName, R> Arbitrary for Similarity<N, D, R>
where
    N: RealField + Arbitrary + Send,
    N::Element: RealField,
    R: AbstractRotation<N, D> + Arbitrary + Send,
    DefaultAllocator: Allocator<N, D>,
    Owned<N, D>: Send,
{
    #[inline]
    fn arbitrary(rng: &mut Gen) -> Self {
        let mut s: N = Arbitrary::arbitrary(rng);
        while s.is_zero() {
            s = Arbitrary::arbitrary(rng)
        }

        Self::from_isometry(Arbitrary::arbitrary(rng), s)
    }
}

  
  
                                              
  
   

                 
impl<N: SimdRealField> Similarity<N, U2, Rotation2<N>>
where
    N::Element: SimdRealField,
{
                                                                                               
       
                 
       
           
                                           
                       
                                                             
                                                                                              
       
                                                                                                    
           
    #[inline]
    pub fn new(translation: Vector2<N>, angle: N, scaling: N) -> Self {
        Self::from_parts(
            Translation::from(translation),
            Rotation2::new(angle),
            scaling,
        )
    }
}

impl<N: SimdRealField> Similarity<N, U2, UnitComplex<N>>
where
    N::Element: SimdRealField,
{
                                                                         
       
                 
       
           
                                           
                       
                                                       
                                                                                        
       
                                                                                                    
           
    #[inline]
    pub fn new(translation: Vector2<N>, angle: N, scaling: N) -> Self {
        Self::from_parts(
            Translation::from(translation),
            UnitComplex::new(angle),
            scaling,
        )
    }
}

               
macro_rules! similarity_construction_impl(
    ($Rot: ty) => {
        impl<N: SimdRealField> Similarity<N, U3, $Rot>
        where N::Element: SimdRealField {
                                                                                             
                       
               
                         
               
                   
                                                   
                               
                                                                                  
                                                                      
                                                              
                                                                   
                                                    
                                                      
               
                                                                                    
                                                                        
                                                                                               
                                                                                                  
               
                                                                                                        
                                                                              
                                                                                               
                                                                                                  
                   
            #[inline]
            pub fn new(translation: Vector3<N>, axisangle: Vector3<N>, scaling: N) -> Self
            {
                Self::from_isometry(Isometry::<_, U3, $Rot>::new(translation, axisangle), scaling)
            }

                                                                                               
                                                                                    
               
                                                                                                        
                      
               
                           
                                                
                                                 
                                                                                                          
                                                                 
               
                         
               
                   
                                                   
                               
                                                                                  
                                                     
                                                        
                                      
               
                                                                                    
                                                                             
                                                        
                                                                                              
               
                                                                                                      
                                                                                   
                                                        
                                                                                              
                   
            #[inline]
            pub fn face_towards(eye:    &Point3<N>,
                                      target: &Point3<N>,
                                      up:     &Vector3<N>,
                                      scaling: N)
                                      -> Self {
                Self::from_isometry(Isometry::<_, U3, $Rot>::face_towards(eye, target, up), scaling)
            }

                                                                          
            #[deprecated(note="renamed to `face_towards`")]
            pub fn new_observer_frames(eye:    &Point3<N>,
                                      target: &Point3<N>,
                                      up:     &Vector3<N>,
                                      scaling: N)
                                      -> Self {
                Self::face_towards(eye, target, up, scaling)
            }

                                                                                   
               
                                                                                                   
                                   
               
                           
                                           
                                                 
                                                                                                 
                                                                                         
               
                         
               
                   
                                                   
                               
                                                                                  
                                                     
                                                        
                                      
               
                                                                                    
                                                                           
                                                                                               
               
                                                                                                      
                                                                                 
                                                                                               
                   
            #[inline]
            pub fn look_at_rh(eye:     &Point3<N>,
                              target:  &Point3<N>,
                              up:      &Vector3<N>,
                              scaling: N)
                              -> Self {
                Self::from_isometry(Isometry::<_, U3, $Rot>::look_at_rh(eye, target, up), scaling)
            }

                                                                                    
               
                                                                                                  
                                   
               
                           
                                           
                                                 
                                                                                                 
                                                                                         
               
                         
               
                   
                                                   
                               
                                                                                  
                                                     
                                                        
                                      
               
                                                                                    
                                                                           
                                                                                              
               
                                                                                                      
                                                                                 
                                                                                              
                   
            #[inline]
            pub fn look_at_lh(eye:     &Point3<N>,
                              target:  &Point3<N>,
                              up:      &Vector3<N>,
                              scaling: N)
                              -> Self {
                Self::from_isometry(Isometry::<_, _, $Rot>::look_at_lh(eye, target, up), scaling)
            }
        }
    }
);

similarity_construction_impl!(Rotation3<N>);
similarity_construction_impl!(UnitQuaternion<N>);
