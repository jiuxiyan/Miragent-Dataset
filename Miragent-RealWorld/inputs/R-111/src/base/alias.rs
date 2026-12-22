#[cfg(any(feature = "alloc", feature = "std"))]
use crate::base::dimension::Dynamic;
use crate::base::dimension::{U1, U2, U3, U4, U5, U6};
use crate::base::storage::Owned;
#[cfg(any(feature = "std", feature = "alloc"))]
use crate::base::vec_storage::VecStorage;
use crate::base::Matrix;

  
  
  
                         
  
  
   
                                                                         
   
                                                                                                                        
#[deprecated(note = "This matrix name contains a typo. Use MatrixMN instead.")]
pub type MatrixNM<N, R, C> = Matrix<N, R, C, Owned<N, R, C>>;

                                                                         
   
                                                                                                                        
pub type MatrixMN<N, R, C> = Matrix<N, R, C, Owned<N, R, C>>;

                                                                            
   
                                                                                                                        
pub type MatrixN<N, D> = Matrix<N, D, D, Owned<N, D, D>>;

                                            
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type DMatrix<N> = Matrix<N, Dynamic, Dynamic, Owned<N, Dynamic, Dynamic>>;

                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx1<N> = Matrix<N, Dynamic, U1, Owned<N, Dynamic, U1>>;
                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx2<N> = Matrix<N, Dynamic, U2, Owned<N, Dynamic, U2>>;
                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx3<N> = Matrix<N, Dynamic, U3, Owned<N, Dynamic, U3>>;
                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx4<N> = Matrix<N, Dynamic, U4, Owned<N, Dynamic, U4>>;
                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx5<N> = Matrix<N, Dynamic, U5, Owned<N, Dynamic, U5>>;
                                                                                       
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type MatrixXx6<N> = Matrix<N, Dynamic, U6, Owned<N, Dynamic, U6>>;

                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix1xX<N> = Matrix<N, U1, Dynamic, Owned<N, U1, Dynamic>>;
                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix2xX<N> = Matrix<N, U2, Dynamic, Owned<N, U2, Dynamic>>;
                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix3xX<N> = Matrix<N, U3, Dynamic, Owned<N, U3, Dynamic>>;
                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix4xX<N> = Matrix<N, U4, Dynamic, Owned<N, U4, Dynamic>>;
                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix5xX<N> = Matrix<N, U5, Dynamic, Owned<N, U5, Dynamic>>;
                                                                                    
   
                                                                                                                        
#[cfg(any(feature = "std", feature = "alloc"))]
pub type Matrix6xX<N> = Matrix<N, U6, Dynamic, Owned<N, U6, Dynamic>>;

                                                       
   
                                                                                                                        
pub type Matrix1<N> = Matrix<N, U1, U1, Owned<N, U1, U1>>;
                                                       
   
                                                                                                                        
pub type Matrix2<N> = Matrix<N, U2, U2, Owned<N, U2, U2>>;
                                                       
   
                                                                                                                        
pub type Matrix3<N> = Matrix<N, U3, U3, Owned<N, U3, U3>>;
                                                       
   
                                                                                                                        
pub type Matrix4<N> = Matrix<N, U4, U4, Owned<N, U4, U4>>;
                                                       
   
                                                                                                                        
pub type Matrix5<N> = Matrix<N, U5, U5, Owned<N, U5, U5>>;
                                                       
   
                                                                                                                        
pub type Matrix6<N> = Matrix<N, U6, U6, Owned<N, U6, U6>>;

                                                
   
                                                                                                                        
pub type Matrix1x2<N> = Matrix<N, U1, U2, Owned<N, U1, U2>>;
                                                
   
                                                                                                                        
pub type Matrix1x3<N> = Matrix<N, U1, U3, Owned<N, U1, U3>>;
                                                
   
                                                                                                                        
pub type Matrix1x4<N> = Matrix<N, U1, U4, Owned<N, U1, U4>>;
                                                
   
                                                                                                                        
pub type Matrix1x5<N> = Matrix<N, U1, U5, Owned<N, U1, U5>>;
                                                
   
                                                                                                                        
pub type Matrix1x6<N> = Matrix<N, U1, U6, Owned<N, U1, U6>>;

                                                
   
                                                                                                                        
pub type Matrix2x3<N> = Matrix<N, U2, U3, Owned<N, U2, U3>>;
                                                
   
                                                                                                                        
pub type Matrix2x4<N> = Matrix<N, U2, U4, Owned<N, U2, U4>>;
                                                
   
                                                                                                                        
pub type Matrix2x5<N> = Matrix<N, U2, U5, Owned<N, U2, U5>>;
                                                
   
                                                                                                                        
pub type Matrix2x6<N> = Matrix<N, U2, U6, Owned<N, U2, U6>>;

                                                
   
                                                                                                                        
pub type Matrix3x4<N> = Matrix<N, U3, U4, Owned<N, U3, U4>>;
                                                
   
                                                                                                                        
pub type Matrix3x5<N> = Matrix<N, U3, U5, Owned<N, U3, U5>>;
                                                
   
                                                                                                                        
pub type Matrix3x6<N> = Matrix<N, U3, U6, Owned<N, U3, U6>>;

                                                
   
                                                                                                                        
pub type Matrix4x5<N> = Matrix<N, U4, U5, Owned<N, U4, U5>>;
                                                
   
                                                                                                                        
pub type Matrix4x6<N> = Matrix<N, U4, U6, Owned<N, U4, U6>>;

                                                
   
                                                                                                                        
pub type Matrix5x6<N> = Matrix<N, U5, U6, Owned<N, U5, U6>>;

                                                
   
                                                                                                                        
pub type Matrix2x1<N> = Matrix<N, U2, U1, Owned<N, U2, U1>>;
                                                
   
                                                                                                                        
pub type Matrix3x1<N> = Matrix<N, U3, U1, Owned<N, U3, U1>>;
                                                
   
                                                                                                                        
pub type Matrix4x1<N> = Matrix<N, U4, U1, Owned<N, U4, U1>>;
                                                
   
                                                                                                                        
pub type Matrix5x1<N> = Matrix<N, U5, U1, Owned<N, U5, U1>>;
                                                
   
                                                                                                                        
pub type Matrix6x1<N> = Matrix<N, U6, U1, Owned<N, U6, U1>>;

                                                
   
                                                                                                                        
pub type Matrix3x2<N> = Matrix<N, U3, U2, Owned<N, U3, U2>>;
                                                
   
                                                                                                                        
pub type Matrix4x2<N> = Matrix<N, U4, U2, Owned<N, U4, U2>>;
                                                
   
                                                                                                                        
pub type Matrix5x2<N> = Matrix<N, U5, U2, Owned<N, U5, U2>>;
                                                
   
                                                                                                                        
pub type Matrix6x2<N> = Matrix<N, U6, U2, Owned<N, U6, U2>>;

                                                
   
                                                                                                                        
pub type Matrix4x3<N> = Matrix<N, U4, U3, Owned<N, U4, U3>>;
                                                
   
                                                                                                                        
pub type Matrix5x3<N> = Matrix<N, U5, U3, Owned<N, U5, U3>>;
                                                
   
                                                                                                                        
pub type Matrix6x3<N> = Matrix<N, U6, U3, Owned<N, U6, U3>>;

                                                
   
                                                                                                                        
pub type Matrix5x4<N> = Matrix<N, U5, U4, Owned<N, U5, U4>>;
                                                
   
                                                                                                                        
pub type Matrix6x4<N> = Matrix<N, U6, U4, Owned<N, U6, U4>>;

                                                
   
                                                                                                                        
pub type Matrix6x5<N> = Matrix<N, U6, U5, Owned<N, U6, U5>>;

  
  
  
                  
  
  
   
                                      
#[cfg(any(feature = "std", feature = "alloc"))]
pub type DVector<N> = Matrix<N, Dynamic, U1, VecStorage<N, Dynamic, U1>>;

                                                   
pub type VectorN<N, D> = Matrix<N, D, U1, Owned<N, D, U1>>;

                                                   
pub type Vector1<N> = Matrix<N, U1, U1, Owned<N, U1, U1>>;
                                                   
pub type Vector2<N> = Matrix<N, U2, U1, Owned<N, U2, U1>>;
                                                   
pub type Vector3<N> = Matrix<N, U3, U1, Owned<N, U3, U1>>;
                                                   
pub type Vector4<N> = Matrix<N, U4, U1, Owned<N, U4, U1>>;
                                                   
pub type Vector5<N> = Matrix<N, U5, U1, Owned<N, U5, U1>>;
                                                   
pub type Vector6<N> = Matrix<N, U6, U1, Owned<N, U6, U1>>;

  
  
  
               
  
  
   
                                   
#[cfg(any(feature = "std", feature = "alloc"))]
pub type RowDVector<N> = Matrix<N, U1, Dynamic, VecStorage<N, U1, Dynamic>>;

                                                
pub type RowVectorN<N, D> = Matrix<N, U1, D, Owned<N, U1, D>>;

                                                
pub type RowVector1<N> = Matrix<N, U1, U1, Owned<N, U1, U1>>;
                                                
pub type RowVector2<N> = Matrix<N, U1, U2, Owned<N, U1, U2>>;
                                                
pub type RowVector3<N> = Matrix<N, U1, U3, Owned<N, U1, U3>>;
                                                
pub type RowVector4<N> = Matrix<N, U1, U4, Owned<N, U1, U4>>;
                                                
pub type RowVector5<N> = Matrix<N, U1, U5, Owned<N, U1, U5>>;
                                                
pub type RowVector6<N> = Matrix<N, U1, U6, Owned<N, U1, U6>>;
