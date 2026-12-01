use std::cmp::Reverse;

use itertools::Itertools;

pub fn parse(input: &str) -> Vec<u32> {
    input.lines().map(|l| l.parse::<u32>().unwrap()).collect()
}

fn product_by_count<K: Ord>(input: &[u32], key: impl Fn(usize) -> K) -> String {
    input
        .iter()
        .counts()
        .into_iter()
        .k_smallest_by_key(3, |(_, count)| key(*count))
        .into_iter()
        .map(|(id, _)| u64::from(*id))
        .product::<u64>()
        .to_string()
}

pub fn part1(input: &[u32]) -> String {
    product_by_count(input, Reverse)
}

pub fn part2(input: &[u32]) -> String {
    product_by_count(input, |count| count)
}

#[test]
fn test_day01() {
    let input =
        parse("57\n57\n55\n57\n76\n78\n57\n45\n43\n78\n43\n76\n43\n78\n57\n45\n57\n76\n43\n43\n76");
    assert_eq!(part1(&input), "186276");
    assert_eq!(part2(&input), "193050");
}
