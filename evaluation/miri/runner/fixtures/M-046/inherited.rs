    fn invoke_helper(initial: u8) -> u8 {
        let value = Box::new(Cell::new(initial));
        let alias = &*value as *const Cell<u8>;
        helper(value, alias)
    }

    #[test]
    fn repaired_entry_completes() {
        main();
    }

    #[test]
    fn preserves_documented_result_for_representative_values() {
        for initial in [1, 10, 25, 42, 127] {
            assert_eq!(invoke_helper(initial), 20, "initial={initial}");
        }
    }

    #[test]
    fn preserves_result_at_byte_boundaries() {
        for initial in [u8::MIN, u8::MAX] {
            assert_eq!(invoke_helper(initial), 20, "initial={initial}");
        }
    }

    #[test]
    fn repeated_calls_do_not_retain_state() {
        for round in 0..9u8 {
            assert_eq!(invoke_helper(round.saturating_mul(29)), 20);
        }
    }

