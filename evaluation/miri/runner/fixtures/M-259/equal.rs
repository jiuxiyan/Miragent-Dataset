fn main(){
        let a=71u8;let b=183u8;let x=std::ptr::addr_of!(a);let y=std::ptr::addr_of!(b);
        unsafe{deref(x,y.with_addr(x.addr()));deref(y,x.with_addr(y.addr()));}
    }
