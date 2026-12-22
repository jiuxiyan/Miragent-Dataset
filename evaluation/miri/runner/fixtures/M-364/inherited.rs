#[test] fn repaired_entry_completes(){main();}
#[test] fn every_fragment_carries_requested_byte(){let source=42u32;for val in [0u8,1,0x42,0xff]{for idx in 0..std::mem::size_of::<*const ()>(){let got=byte_with_provenance(val,&source,idx);assert_eq!(unsafe{got.assume_init()},val);}}}
#[test] fn provenance_source_does_not_change_payload(){let a=1u8;let b=2u64;assert_eq!(unsafe{byte_with_provenance(7,&a,0).assume_init()},7);assert_eq!(unsafe{byte_with_provenance(7,&b,0).assume_init()},7);}
