use crate::base::dimension::{U2, U3};

use crate::geometry::{Isometry, Rotation2, Rotation3, UnitComplex, UnitQuaternion};

                                                                                        
   
                                                                                                                      
   
                                                                    

pub type Isometry2<N> = Isometry<N, U2, UnitComplex<N>>;

                                                                                    
   
                                                                                                                      
   
                                                                 
pub type Isometry3<N> = Isometry<N, U3, UnitQuaternion<N>>;

                                                                                    
   
                                                                                                                      
   
                                                                 
pub type IsometryMatrix2<N> = Isometry<N, U2, Rotation2<N>>;

                                                                                    
   
                                                                                                                      
   
                                                                 
pub type IsometryMatrix3<N> = Isometry<N, U3, Rotation3<N>>;

                                                                                    
                                       
#[allow(dead_code)]
fn ensure_copy() {
    fn is_copy<T: Copy>() {}

    is_copy::<IsometryMatrix2<f32>>();
    is_copy::<IsometryMatrix3<f32>>();
    is_copy::<Isometry2<f32>>();
    is_copy::<Isometry3<f32>>();
}
