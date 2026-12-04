use itertools::Itertools;

pub fn parse(input: &str) -> Vec<&str> {
    input
        .lines()
        .map(str::trim)
        .filter(|line| !line.is_empty())
        .collect()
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
        part1(&parse(
            "rgbrgbrgbr
             ?rv
             o??v???y
             ??bg?v??
             ??b?????
             ???",
        )),
        "16"
    );

    assert_eq!(
        part2(&parse(
            "rro??
             ?g
             ?g???
             ??r?????
             ??g?
             ??
             yy?v?o
             ???v
             b?g??
             ?y??v?or
             ????r?o
             ??
             ?????
             ?r??v?r",
        )),
        "16"
    );
}
