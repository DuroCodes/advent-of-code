use itertools::Itertools;

pub fn parse(input: &str) -> Vec<&str> {
    input.lines().filter(|line| !line.is_empty()).collect()
}

fn repeats(barcode: &str, period: usize) -> bool {
    (0..period).all(|start| {
        barcode
            .bytes()
            .skip(start)
            .step_by(period)
            .filter(|&color| color != b'?')
            .all_equal()
    })
}

fn instructions(barcode: &str) -> usize {
    (1..=barcode.len())
        .find(|&period| repeats(barcode, period))
        .unwrap()
}

pub fn part1(barcodes: &[&str]) -> String {
    barcodes
        .iter()
        .map(|barcode| instructions(barcode))
        .sum::<usize>()
        .to_string()
}

pub fn part2(barcodes: &[&str]) -> String {
    instructions(&barcodes.join("")).to_string()
}

#[test]
fn test_day04() {
    assert_eq!(
        part1(&parse("rgbrgbrgbr\n?rv\no??v???y\n??bg?v??\n??b?????\n???")),
        "16"
    );

    assert_eq!(
        part2(&parse(
            "rro??\n?g\n?g???\n??r?????\n??g?\n??\nyy?v?o\n???v\nb?g??\n?y??v?or\n????r?o\n??\n?????\n?r??v?r"
        )),
        "16"
    );
}
