    fn run_pair(left: i32, right: i32) -> (i32, i32) {
        let mut left = left;
        let mut right = right;
        safe(&mut left, &mut right);
        (left, right)
    }

    #[test]
    fn repaired_entry_completes_under_current_borrow_model() {
        main();
    }

    #[test]
    fn writes_the_two_documented_values() {
        for inputs in [(0, 0), (9, -7), (-200, 300), (1, 2)] {
            assert_eq!(run_pair(inputs.0, inputs.1), (1, 2));
        }
    }

    #[test]
    fn initial_integer_boundaries_do_not_change_the_contract() {
        assert_eq!(run_pair(i32::MIN, i32::MAX), (1, 2));
        assert_eq!(run_pair(i32::MAX, i32::MIN), (1, 2));
        assert_eq!(run_pair(-1, 0), (1, 2));
    }

    #[test]
    fn repeated_calls_are_independent() {
        for round in 0..8 {
            let (left, right) = run_pair(round * 17, -(round * 31));
            assert_eq!(left, 1);
            assert_eq!(right, 2);
        }
    }

