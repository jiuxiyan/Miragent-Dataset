use crate::base::dimension::{U2, U3};

use crate::geometry::{Rotation2, Rotation3, Similarity, UnitComplex, UnitQuaternion};

                               
pub type Similarity2<N> = Similarity<N, U2, UnitComplex<N>>;

                               
pub type Similarity3<N> = Similarity<N, U3, UnitQuaternion<N>>;

                                                                             
pub type SimilarityMatrix2<N> = Similarity<N, U2, Rotation2<N>>;

                                                                             
pub type SimilarityMatrix3<N> = Similarity<N, U3, Rotation3<N>>;
