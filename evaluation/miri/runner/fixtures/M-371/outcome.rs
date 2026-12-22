fn main(){let a=Aligned{_pad:[7;11],packed:Packed{_pad:[8;5],x:0}};let b=Aligned{_pad:[9;11],packed:Packed{_pad:[10;5],x:255}};println!("{} {}",unsafe{foo(&a)},unsafe{foo(&b)});}
