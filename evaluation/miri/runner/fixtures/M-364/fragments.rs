#[inline(never)]fn r27_capture(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64,v6:i64,v7:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,v6,v7));}

fn main(){
    let a=Box::new(41u32);
    let b=[-3i16,0i16,2i16];
    let x0=unsafe{byte_with_provenance(0u8,&*a,0).assume_init()};
    let x1=unsafe{byte_with_provenance(255u8,&b[1],1).assume_init()};
    let x2=unsafe{byte_with_provenance(129u8,&*a,2).assume_init()};
    let x3=unsafe{byte_with_provenance(1u8,&b[1],3).assume_init()};
    let x4=unsafe{byte_with_provenance(128u8,&*a,4).assume_init()};
    let x5=unsafe{byte_with_provenance(66u8,&b[1],5).assume_init()};
    let x6=unsafe{byte_with_provenance(126u8,&*a,6).assume_init()};
    let x7=unsafe{byte_with_provenance(165u8,&b[1],7).assume_init()};
    r27_capture((x0)as i64,(x1)as i64,(x2)as i64,(x3)as i64,(x4)as i64,(x5)as i64,(x6)as i64,(x7)as i64);
}
