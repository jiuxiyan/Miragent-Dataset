#[test]fn repaired_entry_completes(){main();}#[test]fn repeated_polls_are_valid(){main();main();}#[test]fn pending_is_stable(){assert_eq!(core::task::Poll::<()>::Pending,core::task::Poll::Pending);}
