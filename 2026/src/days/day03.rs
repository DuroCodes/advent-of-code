use itertools::Itertools;
use std::collections::HashSet;

pub fn parse(input: &str) -> Vec<Vec<usize>> {
    input
        .lines()
        .map(|line| line.chars().positions(|c| c == '#').collect())
        .collect()
}

fn has_tree(rows: &[Vec<usize>], r: usize, c: usize) -> bool {
    rows.get(r)
        .is_some_and(|cols| cols.binary_search(&c).is_ok())
}

pub fn part1(rows: &[Vec<usize>]) -> String {
    rows.iter()
        .enumerate()
        .flat_map(|(r, cols)| {
            cols.iter()
                .tuple_combinations()
                .map(move |(&left, &right)| (r, left, right - left))
        })
        .filter(|&(r, c, side)| has_tree(rows, r + side, c) && has_tree(rows, r + side, c + side))
        .count()
        .to_string()
}

pub fn part2(rows: &[Vec<usize>]) -> String {
    let trees: HashSet<(_, _)> = rows
        .iter()
        .enumerate()
        .flat_map(|(r, cols)| cols.iter().map(move |&c| (r as i32, c as i32)))
        .collect();

    (trees
        .iter()
        .tuple_combinations()
        .map(|(&(r1, c1), &(r2, c2))| {
            let (dr, dc) = (r2 - r1, c2 - c1);

            [(-dc, dr), (dc, -dr)]
                .into_iter()
                .filter(|&(pr, pc)| {
                    trees.contains(&(r1 + pr, c1 + pc)) && trees.contains(&(r2 + pr, c2 + pc))
                })
                .count()
        })
        .sum::<usize>()
        / 4)
    .to_string()
}

#[test]
fn test_day03() {
    assert_eq!(part1(&parse("#.###\n.##.#\n##.##\n.#.#.\n.##.#")), "1");
    assert_eq!(part1(&parse("#.#.#\n.....\n#.#.#\n.....\n#.#.#")), "5");
    assert_eq!(part1(&parse("#####\n#####\n#####\n#####\n#####")), "30");

    assert_eq!(part2(&parse("..#..\n.....\n#...#\n.....\n..#..")), "1");
    assert_eq!(part2(&parse("#.###\n.##.#\n##.##\n.#.#.\n.##.#")), "5");
}
