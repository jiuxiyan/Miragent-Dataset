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
use crate::base::dimension::{DimName, U2};
use crate::base::{DefaultAllocator, Vector2, Vector3};

use crate::geometry::{
    AbstractRotation, Isometry, Isometry2, Isometry3, IsometryMatrix2, IsometryMatrix3, Point,
    Point3, Rotation, Rotation3, Translation, Translation2, Translation3, UnitComplex,
    UnitQuaternion,
};

impl<N: SimdRealField, D: DimName, R: AbstractRotation<N, D>> Isometry<N, D, R>
where
    N::Element: SimdRealField,
    DefaultAllocator: Allocator<N, D>,
{
                                        
       
                 
       
           
                                                               
       
                                        
                                       
                                 
       
                                        
                                            
                                 
           
    #[inline]
    pub fn identity() -> Self {
        Self::from_parts(Translation::identity(), R::identity())
    }

                                                                                               
                                            
       
                 
       
           
                                           
                       
                                                         
                                                    
                                       
                                                         
       
                                                                         
                                                                                                   
           
    #[inline]
    pub fn rotation_wrt_point(r: R, p: Point<N, D>) -> Self {
        let shift = r.transform_vector(&-&p.coords);
        Self::from_parts(Translation::from(shift + p.coords), r)
    }
}

impl<N: SimdRealField, D: DimName, R: AbstractRotation<N, D>> One for Isometry<N, D, R>
where
    N::Element: SimdRealField,
    DefaultAllocator: Allocator<N, D>,
{
                                        
    #[inline]
    fn one() -> Self {
        Self::identity()
    }
}

impl<N: RealField, D: DimName, R> Distribution<Isometry<N, D, R>> for Standard
where
    R: AbstractRotation<N, D>,
    Standard: Distribution<N> + Distribution<R>,
    DefaultAllocator: Allocator<N, D>,
{
    #[inline]
    fn sample<'a, G: Rng + ?Sized>(&self, rng: &'a mut G) -> Isometry<N, D, R> {
        Isometry::from_parts(rng.gen(), rng.gen())
    }
}

#[cfg(feature = "arbitrary")]
impl<N, D: DimName, R> Arbitrary for Isometry<N, D, R>
where
    N: SimdRealField + Arbitrary + Send,
    N::Element: SimdRealField,
    R: AbstractRotation<N, D> + Arbitrary + Send,
    Owned<N, D>: Send,
    DefaultAllocator: Allocator<N, D>,
{
    #[inline]
    fn arbitrary(rng: &mut Gen) -> Self {
        Self::from_parts(Arbitrary::arbitrary(rng), Arbitrary::arbitrary(rng))
    }
}

  
  
                                              
  
   

                                                           
impl<N: SimdRealField> IsometryMatrix2<N>
where
    N::Element: SimdRealField,
{
                                                                          
       
                                                                    
       
                 
       
           
                       
                                                     
                                                                                 
       
                                                                        
           
    #[inline]
    pub fn new(translation: Vector2<N>, angle: N) -> Self {
        Self::from_parts(
            Translation::from(translation),
            Rotation::<N, U2>::new(angle),
        )
    }

                                                                      
    #[inline]
    pub fn translation(x: N, y: N) -> Self {
        Self::new(Vector2::new(x, y), N::zero())
    }

                                                             
    #[inline]
    pub fn rotation(angle: N) -> Self {
        Self::new(Vector2::zeros(), angle)
    }
}

impl<N: SimdRealField> Isometry2<N>
where
    N::Element: SimdRealField,
{
                                                                          
       
                                                                     
       
                 
       
           
                       
                                                           
                                                                                       
       
                                                                        
           
    #[inline]
    pub fn new(translation: Vector2<N>, angle: N) -> Self {
        Self::from_parts(
            Translation::from(translation),
            UnitComplex::from_angle(angle),
        )
    }

                                                                      
    #[inline]
    pub fn translation(x: N, y: N) -> Self {
        Self::from_parts(Translation2::new(x, y), UnitComplex::identity())
    }

                                                             
    #[inline]
    pub fn rotation(angle: N) -> Self {
        Self::new(Vector2::zeros(), angle)
    }
}

               
macro_rules! basic_isometry_construction_impl(
    ($RotId: ident < $($RotParams: ident),*>) => {
                                                                                
           
                     
           
               
                                               
                           
                                                                          
                                                                  
                                                          
                                                               
                                                
                                                  
           
                                                                              
                                                             
                                                                                         
                                                                                           
           
                                                                                                  
                                                                   
                                                                                         
                                                                                           
               
        #[inline]
        pub fn new(translation: Vector3<N>, axisangle: Vector3<N>) -> Self {
            Self::from_parts(
                Translation::from(translation),
                $RotId::<$($RotParams),*>::from_scaled_axis(axisangle))
        }

                                                                          
        #[inline]
        pub fn translation(x: N, y: N, z: N) -> Self {
            Self::from_parts(Translation3::new(x, y, z), $RotId::identity())
        }

                                                                 
        #[inline]
        pub fn rotation(axisangle: Vector3<N>) -> Self {
            Self::new(Vector3::zeros(), axisangle)
        }
    }
);

macro_rules! look_at_isometry_construction_impl(
    ($RotId: ident < $($RotParams: ident),*>) => {
                                                                                                  
                                                    
           
                                                                                                 
           
                       
                                            
                                             
                                                                                                      
                                                             
           
                     
           
               
                                               
                           
                                                                          
                                                 
                                                    
                                  
           
                                                                              
                                                                  
                                                    
                                                                  
           
                                                                                                
                                                                        
                                                    
                                                                  
               
        #[inline]
        pub fn face_towards(eye:    &Point3<N>,
                            target: &Point3<N>,
                            up:     &Vector3<N>)
                            -> Self {
            Self::from_parts(
                Translation::from(eye.coords.clone()),
                $RotId::face_towards(&(target - eye), up))
        }

                                                             
        #[deprecated(note="renamed to `face_towards`")]
        pub fn new_observer_frame(eye:    &Point3<N>,
                                  target: &Point3<N>,
                                  up:     &Vector3<N>)
                                  -> Self {
            Self::face_towards(eye, target, up)
        }

                                                      
           
                                                                                                                  
                                                                                                  
                                                                                                           
           
                       
                                       
                                             
                                                                                             
                                                                                     
           
                     
           
               
                                               
                           
                                                                          
                                                 
                                                    
                                  
           
                                                                              
                                                                
                                                    
                                                                   
           
                                                                                                
                                                                      
                                                    
                                                                   
               
        #[inline]
        pub fn look_at_rh(eye:    &Point3<N>,
                          target: &Point3<N>,
                          up:     &Vector3<N>)
                          -> Self {
            let rotation = $RotId::look_at_rh(&(target - eye), up);
            let trans    = &rotation * (-eye);

            Self::from_parts(Translation::from(trans.coords), rotation)
        }

                                                     
           
                                                                                                               
                                                                                                  
                                                                                                          
           
                       
                                       
                                             
                                                                                             
                                                                                     
           
                     
           
               
                                               
                           
                                                                          
                                                 
                                                    
                                  
           
                                                                              
                                                                
                                                    
                                                                  
           
                                                                                                
                                                                      
                                                    
                                                                  
               
        #[inline]
        pub fn look_at_lh(eye:    &Point3<N>,
                          target: &Point3<N>,
                          up:     &Vector3<N>)
                          -> Self {
            let rotation = $RotId::look_at_lh(&(target - eye), up);
            let trans    = &rotation * (-eye);

            Self::from_parts(Translation::from(trans.coords), rotation)
        }
    }
);

                                                        
impl<N: SimdRealField> Isometry3<N>
where
    N::Element: SimdRealField,
{
    basic_isometry_construction_impl!(UnitQuaternion<N>);
}

impl<N: SimdRealField> IsometryMatrix3<N>
where
    N::Element: SimdRealField,
{
    basic_isometry_construction_impl!(Rotation3<N>);
}

                                                          
impl<N: SimdRealField> Isometry3<N>
where
    N::Element: SimdRealField,
{
    look_at_isometry_construction_impl!(UnitQuaternion<N>);
}

impl<N: SimdRealField> IsometryMatrix3<N>
where
    N::Element: SimdRealField,
{
    look_at_isometry_construction_impl!(Rotation3<N>);
}
