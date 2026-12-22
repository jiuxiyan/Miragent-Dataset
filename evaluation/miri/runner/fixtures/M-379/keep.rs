// Preservation tests for M-379.




#[test]
fn keep_ascii_control_and_replacement() {
    let replacement = char::from_u32(u32::MAX).unwrap_or(char::REPLACEMENT_CHARACTER);
    __miragent_observe(
        "obs1",
        (cast(&'\t'), cast(&'0'), cast(&'~'), cast(&replacement)),
        (9, 48, 126, 65533),
        (9, 48, 126, 253),
    );
}


#[test]
fn keep_scalar_boundaries() {
    __miragent_observe(
        "obs2",
        (cast(&'\u{d7ff}'), cast(&'\u{e000}'), cast(&'\u{10000}'), cast(&char::MAX)),
        (55295, 57344, 65536, 1114111),
        (55295, 57344, 0, 65535),
    );
}


#[test]
fn keep_values_inside_array() {
    let values = ['R', '\u{7f}', '\u{4e2d}', '🦀', '\0'];
    __miragent_observe(
        "obs3",
        [
            cast(values.as_ptr()),
            cast(values[1..].as_ptr()),
            cast(values[2..].as_ptr()),
            cast(values[3..].as_ptr()),
            cast(values[4..].as_ptr()),
        ],
        [82, 127, 20013, 129408, 0],
        [82, 127, 20013, 129408, 129408],
    );
}
