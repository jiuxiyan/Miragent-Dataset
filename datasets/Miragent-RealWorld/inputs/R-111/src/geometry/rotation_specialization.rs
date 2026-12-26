#[cfg(feature = "arbitrary")]
use crate::base::storage::Owned;
#[cfg(feature = "arbitrary")]
use quickcheck::{Arbitrary, Gen};

use num::Zero;
use rand::distributions::{Distribution, OpenClosed01, Standard};
use rand::Rng;
use simba::scalar::RealField;
use simba::simd::{SimdBool, SimdRealField};
use std::ops::Neg;

use crate::base::dimension::{U1, U2, U3};
use crate::base::storage::Storage;
use crate::base::{Matrix2, Matrix3, MatrixN, Unit, Vector, Vector1, Vector2, Vector3, VectorN};

use crate::geometry::{Rotation2, Rotation3, UnitComplex, UnitQuaternion};

  
  
                      
  
   
                                           
impl<N: SimdRealField> Rotation2<N> {
                                                                       
       
                 
       
           
                                           
                       
                                            
                                                         
       
                                                                                 
           
    pub fn new(angle: N) -> Self {
        let (sia, coa) = angle.simd_sin_cos();
        Self::from_matrix_unchecked(Matrix2::new(coa, -sia, sia, coa))
    }

                                                                                                         
       
       
                                                                           
                                                         
    #[inline]
    pub fn from_scaled_axis<SB: Storage<N, U1>>(axisangle: Vector<N, U1, SB>) -> Self {
        Self::new(axisangle[0])
    }
}

                                                          
impl<N: SimdRealField> Rotation2<N> {
                                                                 
       
                                                                     
                                                                        
                                                                      
                       
    pub fn from_basis_unchecked(basis: &[Vector2<N>; 2]) -> Self {
        let mat = Matrix2::from_columns(&basis[..]);
        Self::from_matrix_unchecked(mat)
    }

                                                                                                 
       
                                                                            
                                                     
                                                                                                          
    pub fn from_matrix(m: &Matrix2<N>) -> Self
    where
        N: RealField,
    {
        Self::from_matrix_eps(m, N::default_epsilon(), 0, Self::identity())
    }

                                                                                                 
       
                                                                                                          
       
                    
       
                                                                            
                                                                                               
                                                                                                           
                                                                                                                     
                                                                                                       
                                       
    pub fn from_matrix_eps(m: &Matrix2<N>, eps: N, mut max_iter: usize, guess: Self) -> Self
    where
        N: RealField,
    {
        if max_iter == 0 {
            max_iter = usize::max_value();
        }

        let mut rot = guess.into_inner();

        for _ in 0..max_iter {
            let axis = rot.column(0).perp(&m.column(0)) + rot.column(1).perp(&m.column(1));
            let denom = rot.column(0).dot(&m.column(0)) + rot.column(1).dot(&m.column(1));

            let angle = axis / (denom.abs() + N::default_epsilon());
            if angle.abs() > eps {
                rot = Self::new(angle) * rot;
            } else {
                break;
            }
        }

        Self::from_matrix_unchecked(rot)
    }

                                                                             
       
                                                                                                   
       
                 
           
                                           
                                             
                                       
                                       
                                                      
                                        
                                                  
           
    #[inline]
    pub fn rotation_between<SB, SC>(a: &Vector<N, U2, SB>, b: &Vector<N, U2, SC>) -> Self
    where
        N: RealField,
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
        crate::convert(UnitComplex::rotation_between(a, b).to_rotation_matrix())
    }

                                                                                            
                                           
       
                 
           
                                           
                                             
                                       
                                       
                                                                   
                                                                   
                                                                                       
                                                                  
           
    #[inline]
    pub fn scaled_rotation_between<SB, SC>(
        a: &Vector<N, U2, SB>,
        b: &Vector<N, U2, SC>,
        s: N,
    ) -> Self
    where
        N: RealField,
        SB: Storage<N, U2>,
        SC: Storage<N, U2>,
    {
        crate::convert(UnitComplex::scaled_rotation_between(a, b, s).to_rotation_matrix())
    }

                                                                       
       
                                                                           
       
                 
           
                                           
                                  
                                       
                                       
                                             
       
                                                 
                                                           
           
    #[inline]
    pub fn rotation_to(&self, other: &Self) -> Self {
        other * self.inverse()
    }

                                                                                            
                                                                                             
    #[inline]
    pub fn renormalize(&mut self)
    where
        N: RealField,
    {
        let mut c = UnitComplex::from(*self);
        let _ = c.renormalize();

        *self = Self::from_matrix_eps(self.matrix(), N::default_epsilon(), 0, c.into())
    }

                                                                                                 
                                    
       
                 
           
                                           
                                  
                                       
                                
                                                     
           
    #[inline]
    pub fn powf(&self, n: N) -> Self {
        Self::new(self.angle() * n)
    }
}

                         
impl<N: SimdRealField> Rotation2<N> {
                           
       
                 
           
                                           
                                  
                                       
                                               
           
    #[inline]
    pub fn angle(&self) -> N {
        self.matrix()[(1, 0)].simd_atan2(self.matrix()[(0, 0)])
    }

                                                                      
       
                 
           
                                           
                                  
                                       
                                       
                                                       
           
    #[inline]
    pub fn angle_to(&self, other: &Self) -> N {
        self.rotation_to(other).angle()
    }

                                                              
       
                                                                           
                                                     
    #[inline]
    pub fn scaled_axis(&self) -> VectorN<N, U1> {
        Vector1::new(self.angle())
    }
}

impl<N: SimdRealField> Distribution<Rotation2<N>> for Standard
where
    N::Element: SimdRealField,
    OpenClosed01: Distribution<N>,
{
                                                         
    #[inline]
    fn sample<'a, R: Rng + ?Sized>(&self, rng: &'a mut R) -> Rotation2<N> {
        Rotation2::new(rng.sample(OpenClosed01) * N::simd_two_pi())
    }
}

#[cfg(feature = "arbitrary")]
impl<N: SimdRealField + Arbitrary> Arbitrary for Rotation2<N>
where
    N::Element: SimdRealField,
    Owned<N, U2, U2>: Send,
{
    #[inline]
    fn arbitrary(g: &mut Gen) -> Self {
        Self::new(N::arbitrary(g))
    }
}

  
  
                      
  
   
                                               
impl<N: SimdRealField> Rotation3<N>
where
    N::Element: SimdRealField,
{
                                                                         
       
                   
                                                                                                     
                                                           
       
                 
           
                                           
                       
                                                     
                                                              
                                                           
                                            
                                              
                                            
       
                                                                                     
                                                                                       
       
                                            
                                                                                   
           
    pub fn new<SB: Storage<N, U3>>(axisangle: Vector<N, U3, SB>) -> Self {
        let axisangle = axisangle.into_owned();
        let (axis, angle) = Unit::new_and_get(axisangle);
        Self::from_axis_angle(&axis, angle)
    }

                                                                              
       
                                                   
       
                 
           
                                           
                       
                                                     
                                                              
                                                           
                                            
                                              
                                            
       
                                                                                     
                                                                                       
       
                                            
                                                                                                
           
    pub fn from_scaled_axis<SB: Storage<N, U3>>(axisangle: Vector<N, U3, SB>) -> Self {
        Self::new(axisangle)
    }

                                                                      
       
                 
           
                                           
                       
                                                     
                                     
                                           
                                                           
                                            
                                              
                                                           
       
                                              
                                       
                                                                                     
                                                                                       
       
                                            
                                                                                                
           
    pub fn from_axis_angle<SB>(axis: &Unit<Vector<N, U3, SB>>, angle: N) -> Self
    where
        SB: Storage<N, U3>,
    {
        angle.simd_ne(N::zero()).if_else(
            || {
                let ux = axis.as_ref()[0];
                let uy = axis.as_ref()[1];
                let uz = axis.as_ref()[2];
                let sqx = ux * ux;
                let sqy = uy * uy;
                let sqz = uz * uz;
                let (sin, cos) = angle.simd_sin_cos();
                let one_m_cos = N::one() - cos;

                Self::from_matrix_unchecked(MatrixN::<N, U3>::new(
                    sqx + (N::one() - sqx) * cos,
                    ux * uy * one_m_cos - uz * sin,
                    ux * uz * one_m_cos + uy * sin,
                    ux * uy * one_m_cos + uz * sin,
                    sqy + (N::one() - sqy) * cos,
                    uy * uz * one_m_cos - ux * sin,
                    ux * uz * one_m_cos - uy * sin,
                    uy * uz * one_m_cos + ux * sin,
                    sqz + (N::one() - sqz) * cos,
                ))
            },
            Self::identity,
        )
    }

                                                 
       
                                                                                   
       
                 
           
                                           
                                  
                                                              
                                       
                                                            
                                                            
                                                            
           
    pub fn from_euler_angles(roll: N, pitch: N, yaw: N) -> Self {
        let (sr, cr) = roll.simd_sin_cos();
        let (sp, cp) = pitch.simd_sin_cos();
        let (sy, cy) = yaw.simd_sin_cos();

        Self::from_matrix_unchecked(MatrixN::<N, U3>::new(
            cy * cp,
            cy * sp * sr - sy * cr,
            cy * sp * cr + sy * sr,
            sy * cp,
            sy * sp * sr + cy * cr,
            sy * sp * cr - cy * sr,
            -sp,
            cp * sr,
            cp * cr,
        ))
    }
}

                                                          
impl<N: SimdRealField> Rotation3<N>
where
    N::Element: SimdRealField,
{
                                                                                             
                                        
       
                                                    
       
                   
                                                                                                  
                                                                                            
                                                              
       
                 
           
                                           
                       
                                             
                                              
                              
       
                                                     
                                                                 
           
    #[inline]
    pub fn face_towards<SB, SC>(dir: &Vector<N, U3, SB>, up: &Vector<N, U3, SC>) -> Self
    where
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
        let zaxis = dir.normalize();
        let xaxis = up.cross(&zaxis).normalize();
        let yaxis = zaxis.cross(&xaxis).normalize();

        Self::from_matrix_unchecked(MatrixN::<N, U3>::new(
            xaxis.x, yaxis.x, zaxis.x, xaxis.y, yaxis.y, zaxis.y, xaxis.z, yaxis.z, zaxis.z,
        ))
    }

                                                          
    #[deprecated(note = "renamed to `face_towards`")]
    pub fn new_observer_frames<SB, SC>(dir: &Vector<N, U3, SB>, up: &Vector<N, U3, SC>) -> Self
    where
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
        Self::face_towards(dir, up)
    }

                                                                      
       
                                                                      
                                                                                           
                           
       
                   
                                                              
                                                                                         
                                                                        
       
                 
           
                                           
                       
                                             
                                              
                              
       
                                                   
                                                                  
           
    #[inline]
    pub fn look_at_rh<SB, SC>(dir: &Vector<N, U3, SB>, up: &Vector<N, U3, SC>) -> Self
    where
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
        Self::face_towards(&dir.neg(), up).inverse()
    }

                                                                     
       
                                                                      
                                                                                          
                           
       
                   
                                                              
                                                                                         
                                                                        
       
                 
           
                                           
                       
                                             
                                              
                              
       
                                                   
                                                                 
           
    #[inline]
    pub fn look_at_lh<SB, SC>(dir: &Vector<N, U3, SB>, up: &Vector<N, U3, SC>) -> Self
    where
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
        Self::face_towards(dir, up).inverse()
    }
}

                                                          
impl<N: SimdRealField> Rotation3<N>
where
    N::Element: SimdRealField,
{
                                                                             
       
                                                                                                   
       
                 
           
                                           
                                             
                                            
                                            
                                                               
                                                          
                                                                    
           
    #[inline]
    pub fn rotation_between<SB, SC>(a: &Vector<N, U3, SB>, b: &Vector<N, U3, SC>) -> Option<Self>
    where
        N: RealField,
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
        Self::scaled_rotation_between(a, b, N::one())
    }

                                                                                            
                                           
       
                 
           
                                           
                                             
                                            
                                            
                                                                            
                                                                            
                                                                                       
                                                                  
           
    #[inline]
    pub fn scaled_rotation_between<SB, SC>(
        a: &Vector<N, U3, SB>,
        b: &Vector<N, U3, SC>,
        n: N,
    ) -> Option<Self>
    where
        N: RealField,
        SB: Storage<N, U3>,
        SC: Storage<N, U3>,
    {
                                                
        if let (Some(na), Some(nb)) = (a.try_normalize(N::zero()), b.try_normalize(N::zero())) {
            let c = na.cross(&nb);

            if let Some(axis) = Unit::try_new(c, N::default_epsilon()) {
                return Some(Self::from_axis_angle(&axis, na.dot(&nb).acos() * n));
            }

                          
            if na.dot(&nb) < N::zero() {
                     
                  
                                                                                       
                                   
                return None;
            }
        }

        Some(Self::identity())
    }

                                                                       
       
                                                                           
       
                 
           
                                           
                                             
                                                                       
                                                                       
                                             
                                                                   
           
    #[inline]
    pub fn rotation_to(&self, other: &Self) -> Self {
        other * self.inverse()
    }

                                                                                                
                                                                              
       
                 
           
                                           
                                                   
                                                                    
                        
                                                           
                                
                                                                         
                                     
           
    #[inline]
    pub fn powf(&self, n: N) -> Self
    where
        N: RealField,
    {
        if let Some(axis) = self.axis() {
            Self::from_axis_angle(&axis, self.angle() * n)
        } else if self.matrix()[(0, 0)] < N::zero() {
            let minus_id = MatrixN::<N, U3>::from_diagonal_element(-N::one());
            Self::from_matrix_unchecked(minus_id)
        } else {
            Self::identity()
        }
    }

                                                                 
       
                                                                     
                                                                        
                                                                      
                       
    pub fn from_basis_unchecked(basis: &[Vector3<N>; 3]) -> Self {
        let mat = Matrix3::from_columns(&basis[..]);
        Self::from_matrix_unchecked(mat)
    }

                                                                                                 
       
                                                                            
                                                     
                                                                                                          
    pub fn from_matrix(m: &Matrix3<N>) -> Self
    where
        N: RealField,
    {
        Self::from_matrix_eps(m, N::default_epsilon(), 0, Self::identity())
    }

                                                                                                 
       
                                                                                                          
       
                    
       
                                                                            
                                                                                               
                                                                                                           
                                                                                                                 
                                                                                                       
                                       
    pub fn from_matrix_eps(m: &Matrix3<N>, eps: N, mut max_iter: usize, guess: Self) -> Self
    where
        N: RealField,
    {
        if max_iter == 0 {
            max_iter = usize::max_value();
        }

        let mut rot = guess.into_inner();

        for _ in 0..max_iter {
            let axis = rot.column(0).cross(&m.column(0))
                + rot.column(1).cross(&m.column(1))
                + rot.column(2).cross(&m.column(2));
            let denom = rot.column(0).dot(&m.column(0))
                + rot.column(1).dot(&m.column(1))
                + rot.column(2).dot(&m.column(2));

            let axisangle = axis / (denom.abs() + N::default_epsilon());

            if let Some((axis, angle)) = Unit::try_new_and_get(axisangle, eps) {
                rot = Rotation3::from_axis_angle(&axis, angle) * rot;
            } else {
                break;
            }
        }

        Self::from_matrix_unchecked(rot)
    }

                                                                                            
                                                                                             
    #[inline]
    pub fn renormalize(&mut self)
    where
        N: RealField,
    {
        let mut c = UnitQuaternion::from(*self);
        let _ = c.renormalize();

        *self = Self::from_matrix_eps(self.matrix(), N::default_epsilon(), 0, c.into())
    }
}

                                  
impl<N: SimdRealField> Rotation3<N> {
                                      
       
                 
           
                                           
                                                   
                                                                    
                                                          
                                               
           
    #[inline]
    pub fn angle(&self) -> N {
        ((self.matrix()[(0, 0)] + self.matrix()[(1, 1)] + self.matrix()[(2, 2)] - N::one())
            / crate::convert(2.0))
        .simd_acos()
    }

                                                                              
       
                 
           
                                           
                                                   
                                                                    
                        
                                                           
                                                       
       
                                  
                                                         
                                      
           
    #[inline]
    pub fn axis(&self) -> Option<Unit<Vector3<N>>>
    where
        N: RealField,
    {
        let axis = VectorN::<N, U3>::new(
            self.matrix()[(2, 1)] - self.matrix()[(1, 2)],
            self.matrix()[(0, 2)] - self.matrix()[(2, 0)],
            self.matrix()[(1, 0)] - self.matrix()[(0, 1)],
        );

        Unit::try_new(axis, N::default_epsilon())
    }

                                                           
       
                 
           
                                           
                                                   
                                                    
                                            
                                                                            
           
    #[inline]
    pub fn scaled_axis(&self) -> Vector3<N>
    where
        N: RealField,
    {
        if let Some(axis) = self.axis() {
            axis.into_inner() * self.angle()
        } else {
            Vector::zero()
        }
    }

                                                                       
       
                                            
       
                 
           
                                           
                                                   
                                                                    
                        
                                                           
                                                   
                                                
                                                 
       
                                  
                                                         
                                            
           
    #[inline]
    pub fn axis_angle(&self) -> Option<(Unit<Vector3<N>>, N)>
    where
        N: RealField,
    {
        if let Some(axis) = self.axis() {
            Some((axis, self.angle()))
        } else {
            None
        }
    }

                                                                      
       
                 
           
                                           
                                             
                                                                       
                                                                       
                                                                               
           
    #[inline]
    pub fn angle_to(&self, other: &Self) -> N
    where
        N::Element: SimdRealField,
    {
        self.rotation_to(other).angle()
    }

                                             
       
                                                               
    #[deprecated(note = "This is renamed to use `.euler_angles()`.")]
    pub fn to_euler_angles(&self) -> (N, N, N)
    where
        N: RealField,
    {
        self.euler_angles()
    }

                                                                    
       
                                                               
       
                 
           
                                           
                                  
                                                              
                                       
                                                            
                                                            
                                                            
           
    pub fn euler_angles(&self) -> (N, N, N)
    where
        N: RealField,
    {
                                                                                                             
                                                                             
        if self[(2, 0)].abs() < N::one() {
            let yaw = -self[(2, 0)].asin();
            let roll = (self[(2, 1)] / yaw.cos()).atan2(self[(2, 2)] / yaw.cos());
            let pitch = (self[(1, 0)] / yaw.cos()).atan2(self[(0, 0)] / yaw.cos());
            (roll, yaw, pitch)
        } else if self[(2, 0)] <= -N::one() {
            (self[(0, 1)].atan2(self[(0, 2)]), N::frac_pi_2(), N::zero())
        } else {
            (
                -self[(0, 1)].atan2(-self[(0, 2)]),
                -N::frac_pi_2(),
                N::zero(),
            )
        }
    }
}

impl<N: SimdRealField> Distribution<Rotation3<N>> for Standard
where
    N::Element: SimdRealField,
    OpenClosed01: Distribution<N>,
{
                                                         
    #[inline]
    fn sample<'a, R: Rng + ?Sized>(&self, rng: &mut R) -> Rotation3<N> {
                      
                                         
                                                                                          

                                             
        let theta = N::simd_two_pi() * rng.sample(OpenClosed01);
        let (ts, tc) = theta.simd_sin_cos();
        let a = MatrixN::<N, U3>::new(
            tc,
            ts,
            N::zero(),
            -ts,
            tc,
            N::zero(),
            N::zero(),
            N::zero(),
            N::one(),
        );

                                           
        let phi = N::simd_two_pi() * rng.sample(OpenClosed01);
        let z = rng.sample(OpenClosed01);
        let (ps, pc) = phi.simd_sin_cos();
        let sqrt_z = z.simd_sqrt();
        let v = Vector3::new(pc * sqrt_z, ps * sqrt_z, (N::one() - z).simd_sqrt());
        let mut b = v * v.transpose();
        b += b;
        b -= MatrixN::<N, U3>::identity();

        Rotation3::from_matrix_unchecked(b * a)
    }
}

#[cfg(feature = "arbitrary")]
impl<N: SimdRealField + Arbitrary> Arbitrary for Rotation3<N>
where
    N::Element: SimdRealField,
    Owned<N, U3, U3>: Send,
    Owned<N, U3>: Send,
{
    #[inline]
    fn arbitrary(g: &mut Gen) -> Self {
        Self::new(VectorN::arbitrary(g))
    }
}
