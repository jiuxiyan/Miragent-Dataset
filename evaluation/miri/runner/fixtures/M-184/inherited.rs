#[test] fn repaired_entry_completes(){main();}
#[test] fn reports_every_valid_length(){let data=[10i32,20,30,40,50];for len in 0..=data.len(){let slice:*const[i32]=&data[..len];assert_eq!(unsafe{deref_meta(&slice)},len);}}
#[test] fn ignores_slice_contents(){let a=[0i32;3];let b=[99i32;3];let pa:*const[i32]=&a;let pb:*const[i32]=&b;assert_eq!(unsafe{deref_meta(&pa)},3);assert_eq!(unsafe{deref_meta(&pb)},3);}
