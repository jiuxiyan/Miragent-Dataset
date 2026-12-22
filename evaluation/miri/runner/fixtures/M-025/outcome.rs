#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut cells=[17i32,-81,-81,99];let (left,right)=cells.split_at_mut(2);
        inner(&mut left[1],&right[0]);
__capture_client_words((cells[0]) as i64,(cells[1]) as i64,(cells[2]) as i64,(cells[3]) as i64);
}
