    fn invoke(value: char) -> u32 {
        cast(&value as *const char)
    }

    #[test]
    fn repaired_entry_completes() {
        main();
    }

    #[test]
    fn converts_ascii_and_control_boundaries() {
        for value in ['\0', '\u{1}', 'A', 'z', '\u{7f}'] {
            assert_eq!(invoke(value), value as u32, "value={value:?}");
        }
    }

    #[test]
    fn converts_unicode_boundaries_without_truncation() {
        for value in [
            '\u{80}',
            '\u{4e2d}',
            '🦀',
            '\u{d7ff}',
            '\u{e000}',
            char::MAX,
        ] {
            assert_eq!(invoke(value), value as u32, "value={value:?}");
        }
    }

    #[test]
    fn repeated_mixed_conversions_are_stable() {
        let values = ['R', 'ß', '\u{6c34}', '🦀', '\0', char::MAX, 'R'];
        for value in values {
            assert_eq!(invoke(value), value as u32);
        }
    }

