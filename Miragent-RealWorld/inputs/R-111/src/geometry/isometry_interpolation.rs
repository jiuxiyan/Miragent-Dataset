use crate::{Isometry2, Isometry3, IsometryMatrix2, IsometryMatrix3, RealField, SimdRealField};

                   
impl<N: SimdRealField> Isometry3<N> {
                                                                                                  
                                                            
       
                                                                                                  
                                                                               
       
                   
       
           
                                                                           
       
                                                  
                                                   
                                                                                          
                                                                                    
                                                 
                                                 
       
                                                     
       
                                                                         
                                                                                          
           
    #[inline]
    pub fn lerp_slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.slerp(&other.rotation, t);
        Self::from_parts(tr.into(), rot)
    }

                                                                                                             
                                                            
       
                                                                                                         
                             
       
                   
       
           
                                                                           
       
                                                  
                                                   
                                                                                          
                                                                                    
                                                 
                                                 
       
                                                     
       
                                                                         
                                                                                          
           
    #[inline]
    pub fn try_lerp_slerp(&self, other: &Self, t: N, epsilon: N) -> Option<Self>
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.try_slerp(&other.rotation, t, epsilon)?;
        Some(Self::from_parts(tr.into(), rot))
    }
}

impl<N: SimdRealField> IsometryMatrix3<N> {
                                                                                                  
                                                            
       
                                                                                                  
                                                                               
       
                   
       
           
                                                                            
       
                                                  
                                                   
                                                                                     
                                                                               
                                                       
                                                       
       
                                                     
       
                                                                         
                                                                                          
           
    #[inline]
    pub fn lerp_slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.slerp(&other.rotation, t);
        Self::from_parts(tr.into(), rot)
    }

                                                                                                             
                                                            
       
                                                                                                         
                             
       
                   
       
           
                                                                            
       
                                                  
                                                   
                                                                                     
                                                                               
                                                       
                                                       
       
                                                     
       
                                                                         
                                                                                          
           
    #[inline]
    pub fn try_lerp_slerp(&self, other: &Self, t: N, epsilon: N) -> Option<Self>
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.try_slerp(&other.rotation, t, epsilon)?;
        Some(Self::from_parts(tr.into(), rot))
    }
}

impl<N: SimdRealField> Isometry2<N> {
                                                                                                  
                                                            
       
                                                                                                  
                                                                               
       
                   
       
           
                                           
                                                                        
       
                                             
                                             
                                                               
                                                         
                                                 
                                                 
       
                                                     
       
                                                                    
                                                                                
           
    #[inline]
    pub fn lerp_slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.slerp(&other.rotation, t);
        Self::from_parts(tr.into(), rot)
    }
}

impl<N: SimdRealField> IsometryMatrix2<N> {
                                                                                                  
                                                            
       
                                                                                                  
                                                                               
       
                   
       
           
                                           
                                                                            
       
                                             
                                             
                                                             
                                                       
                                                       
                                                       
       
                                                     
       
                                                                    
                                                                                
           
    #[inline]
    pub fn lerp_slerp(&self, other: &Self, t: N) -> Self
    where
        N: RealField,
    {
        let tr = self.translation.vector.lerp(&other.translation.vector, t);
        let rot = self.rotation.slerp(&other.rotation, t);
        Self::from_parts(tr.into(), rot)
    }
}
