fn main(){let a=E::V0;let b=E::V1;let da=std::mem::discriminant(&a);let db=std::mem::discriminant(&b);println!("{} {} {}",da!=db,std::mem::size_of_val(&a),std::mem::align_of_val(&b));}
