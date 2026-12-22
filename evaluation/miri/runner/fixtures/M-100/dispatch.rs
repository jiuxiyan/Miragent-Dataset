fn main(){
    for x in [i32::MIN,71,-4097,0,i32::MAX]{
        let receiver: Box<dyn T1>=Box::new(x);receiver.method1();
    }
}