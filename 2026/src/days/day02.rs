use itertools::Itertools;

pub fn parse(input: &str) -> Vec<u8> {
    input
        .trim()
        .chars()
        .map(|c| match c {
            'r' => 0,
            'o' => 1,
            'y' => 2,
            'g' => 3,
            'b' => 4,
            'v' => 5,
            _ => panic!("invalid color: {c}"),
        })
        .collect()
}

fn step(from: u8, to: u8) -> u64 {
    u64::from((to + 5 - from) % 6 + 1)
}

pub fn part1(input: &[u8]) -> String {
    input
        .iter()
        .fold((0u8, 0u64), |(color, total), &target| {
            (target, total + step(color, target))
        })
        .1
        .to_string()
}

pub fn part2(input: &[u8]) -> String {
    let counts = (0..6u8)
        .map(|c| input.iter().filter(|&&color| color == c).count())
        .collect_array::<6>()
        .unwrap();

    (0..input.len())
        .fold((counts, 0u8, 0u64), |(counts, color, total), _| {
            let target = (0..6u8)
                .filter(|&t| counts[t as usize] > 0)
                .max_by_key(|&t| step(color, t))
                .unwrap();

            (
                (0..6)
                    .map(|i| counts[i] - usize::from(i == target as usize))
                    .collect_array()
                    .unwrap(),
                target,
                total + step(color, target),
            )
        })
        .2
        .to_string()
}

#[test]
fn test_day02() {
    assert_eq!(part1(&parse("obbvb")), "16");
    assert_eq!(part1(&parse("roygbv")), "11");
    assert_eq!(part1(&parse("vbgyor")), "30");
    assert_eq!(part1(&parse("vvvvvv")), "35");

    assert_eq!(part2(&parse("rybryb")), "32");
    assert_eq!(part2(&parse("vrvbvg")), "33");
    assert_eq!(part2(&parse("groovyyoyo")), "55");
    assert_eq!(part2(&parse("roygbvroygbvroygbv")), "103");
}
