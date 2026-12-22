#[test] fn repaired_entry_completes(){main();}
#[test] fn preserves_some_payloads(){for value in [-7,-1,1,42,i32::MAX]{let nz=std::num::NonZero::new(value).unwrap();let mut item=Option::Some(nz);set_discriminant(&mut item);match item{Option::Some(got)=>assert_eq!(got.get(),value),Option::None=>panic!("lost payload")}}}
#[test] fn repeated_calls_are_noops(){let mut item=Option::Some(std::num::NonZero::new(9).unwrap());for _ in 0..7{set_discriminant(&mut item);}match item{Option::Some(v)=>assert_eq!(v.get(),9),Option::None=>panic!("lost")}}
