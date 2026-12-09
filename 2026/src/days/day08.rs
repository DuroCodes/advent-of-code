pub struct Word {
    seed: String,
    start: usize,
    length: usize,
}

fn value<'a>(input: &'a str, label: &str) -> &'a str {
    input
        .lines()
        .find_map(|line| line.trim().strip_prefix(label))
        .unwrap()
        .trim()
}

pub fn parse(input: &str) -> Word {
    Word {
        seed: value(input, "Seed:").to_string(),
        start: value(input, "Password start:").parse().unwrap(),
        length: value(input, "Password length:").parse().unwrap(),
    }
}

fn triangular(need: usize) -> usize {
    let disc = need * 8 + 1;
    let root = disc.isqrt();

    match root * root == disc {
        true => (root - 1) / 2,
        false => root.div_ceil(2),
    }
}

fn at(seed: &str, pos: usize) -> u8 {
    seed.as_bytes().get(pos).copied().unwrap_or_else(|| {
        let n = triangular(pos - seed.len() + 1);
        let off = pos - seed.len() - n * (n - 1) / 2;
        at(seed, n * 2 - 2 - off)
    })
}

fn password(word: &Word, shift: usize) -> String {
    let start = word.start + shift - 1;

    (0..word.length)
        .map(|i| at(&word.seed, start + i) as char)
        .collect()
}

pub fn part1(word: &Word) -> String {
    password(word, 0)
}

pub fn part2(word: &Word) -> String {
    password(word, 100_000_000_000_000)
}

#[test]
fn test_day08() {
    let word = parse("Seed: abcde\nPassword start: 60\nPassword length: 8");

    assert_eq!(part1(&word), "dceacbed");
    assert_eq!(part2(&word), "edebcaac");
}
