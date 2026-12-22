#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64,v6:i64,v7:i64,v8:i64,v9:i64,v10:i64,v11:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,v6,v7,v8,v9,v10,v11,));}
fn main(){
let a=(-37i32,64i32);let b=(i32::MAX,i32::MIN);
        let x=direct_raw(&a);let y=via_ref(&a);
        let z=via_ref(&b);let w=direct_raw(&b);
        let aa=std::ptr::addr_of!(a.0);let bb=std::ptr::addr_of!(b.0);
        let rx=if x==aa {unsafe{*x}}else{0};let ry=if y==aa {unsafe{*y}}else{0};
        let rz=if z==bb {unsafe{*z}}else{0};let rw=if w==bb {unsafe{*w}}else{0};
__capture_client_words((x==aa) as i64,(y==aa) as i64,(z==bb) as i64,(w==bb) as i64,(rx) as i64,(ry) as i64,(rz) as i64,(rw) as i64,(a.0) as i64,(a.1) as i64,(b.0) as i64,(b.1) as i64);
}
