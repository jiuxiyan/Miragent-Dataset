    fn invoke(initial: i32) -> i32 {
        demo_box_advanced_unique(Box::new(initial))
    }

    #[test]
    fn repaired_entry_completes_under_current_borrow_model() {
        main();
    }

    #[test]
    fn returns_the_explicitly_documented_value() {
        for initial in [0, 1, -1, 7, 42, -500] {
            assert_eq!(invoke(initial), 5, "initial={initial}");
        }
    }

    #[test]
    fn integer_boundaries_do_not_change_the_result() {
        assert_eq!(invoke(i32::MIN), 5);
        assert_eq!(invoke(i32::MAX), 5);
    }

    #[test]
    fn repeated_calls_do_not_observe_a_stale_leak() {
        for initial in 0..7 {
            assert_eq!(invoke(initial * 101), 5);
        }
    }

