use crate::base::dimension::{U2, U3};

use crate::geometry::{TAffine, TGeneral, TProjective, Transform};

                                                                                               
pub type Transform2<N> = Transform<N, U2, TGeneral>;
                                                                                
pub type Projective2<N> = Transform<N, U2, TProjective>;
                                                                   
pub type Affine2<N> = Transform<N, U2, TAffine>;

                                                                                               
pub type Transform3<N> = Transform<N, U3, TGeneral>;
                                                                                
pub type Projective3<N> = Transform<N, U3, TProjective>;
                                                                   
pub type Affine3<N> = Transform<N, U3, TAffine>;
