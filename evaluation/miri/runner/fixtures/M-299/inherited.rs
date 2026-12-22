    #[test]
    fn repaired_entry_completes() {
        main();
    }

    #[test]
    fn returns_some_pointing_to_the_second_field() {
        for pair in [(1, 2), (-7, 99), (0, 0), (123, -456)] {
            let mut value = pair;
            let observed = foo(&mut value).expect("the original function returns Some");
            assert_eq!(*observed, pair.1);
        }
    }

    #[test]
    fn returned_reference_mutates_only_the_second_field() {
        let scenarios = [
            ((1, 2), 20),
            ((-5, 8), -80),
            ((i32::MIN, i32::MAX), 0),
        ];
        for (initial, replacement) in scenarios {
            let mut value = initial;
            {
                let second = foo(&mut value).expect("expected a field reference");
                *second = replacement;
            }
            assert_eq!(value.0, initial.0);
            assert_eq!(value.1, replacement);
        }
    }

    #[test]
    fn repeated_borrows_remain_live_and_independent() {
        let mut value = (77, -1);
        for replacement in [0, 1, -1, 500, i32::MIN, i32::MAX] {
            let prior_second = value.1;
            {
                let second = foo(&mut value).expect("expected Some on every call");
                assert_eq!(*second, prior_second);
                *second = replacement;
            }
            assert_eq!(value.0, 77);
            assert_eq!(value.1, replacement);
        }
    }
