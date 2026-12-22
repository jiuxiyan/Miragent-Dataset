use crate::{RealField, Rotation2, Rotation3, SimdRealField, UnitComplex, UnitQuaternion};

                   
impl<N: SimdRealField> Rotation2<N> {
                                                                     
       
                   
       
           
                                           
                                            
       
                                                               
                                                         
       
                                               
       
                                                                      
           
    #[inline]
    pub fn slerp(&self, other: &Self, t: N) -> Self
    where
        N::Element: SimdRealField,
    {
        let c1 = UnitComplex::from(*self);
        let c2 = UnitComplex::from(*other);
        c1.slerp(&c2, t).into()
    }
}

impl<N: SimdRealField> Rotation3<N> {
                                                                     
       
                                                                                                  
                                                                          
       
                   
       
           
                                            
       
                                                                                     
                                                                               
       
                                         
       
                                                                              
           
    #[inline]
    pub fn slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        let q1 = UnitQuaternion::from(*self);
        let q2 = UnitQuaternion::from(*other);
        q1.slerp(&q2, t).into()
    }

                                                                                                   
                                                                                                 
                          
       
                   
                                                         
                                                             
                                                                      
                                                                                           
                                 
    #[inline]
    pub fn try_slerp(&self, other: &Self, t: N, epsilon: N) -> Option<Self>
    where
        N: RealField,
    {
        let q1 = Rotation3::from(*self);
        let q2 = Rotation3::from(*other);
        q1.try_slerp(&q2, t, epsilon).map(|q| q.into())
    }
}
