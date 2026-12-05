use itertools::Itertools;
use std::collections::HashSet;

pub enum Button {
    Append(u64),
    Mul(u64),
    Div(u64),
    Swap(u64, u64),
    Oct,
    Bksp,
}

fn button(label: &str) -> Button {
    match label.as_bytes() {
        b"oct" => Button::Oct,
        b"bksp" => Button::Bksp,
        [b'*', ..] => Button::Mul(label[1..].parse().unwrap()),
        [b'/', ..] => Button::Div(label[1..].parse().unwrap()),
        _ => label
            .split_once("->")
            .map(|(from, to)| Button::Swap(from.parse().unwrap(), to.parse().unwrap()))
            .unwrap_or_else(|| Button::Append(label.parse().unwrap())),
    }
}

pub fn parse(input: &str) -> Vec<Button> {
    input
        .split_whitespace()
        .map(|label| button(label.trim_matches(['[', ']'])))
        .collect()
}

fn press(value: u64, button: &Button, cap: Option<u64>) -> u64 {
    let next = match button {
        Button::Append(n) => value * 10 + n,
        Button::Mul(n) => value * n,
        Button::Div(n) => value / n,
        Button::Bksp => value / 10,
        Button::Oct => format!("{value:o}").parse().unwrap(),
        Button::Swap(from, to) => value
            .to_string()
            .replace(&from.to_string(), &to.to_string())
            .parse()
            .unwrap(),
    };

    cap.filter(|&max| next > max).map(|_| value).unwrap_or(next)
}

fn grow(
    buttons: &[Button],
    seen: HashSet<u64>,
    edge: HashSet<u64>,
    rounds: Option<usize>,
    cap: Option<u64>,
) -> HashSet<u64> {
    match (rounds, edge.is_empty()) {
        (Some(0), _) | (_, true) => seen,
        _ => {
            let edge: HashSet<_> = edge
                .iter()
                .cartesian_product(buttons)
                .map(|(&value, button)| press(value, button, cap))
                .filter(|next| !seen.contains(next))
                .collect();

            let seen = (!edge.is_empty())
                .then(|| seen.union(&edge).copied().collect())
                .unwrap_or(seen);

            grow(buttons, seen, edge, rounds.map(|n| n - 1), cap)
        }
    }
}

fn sum_reachable(buttons: &[Button], rounds: Option<usize>, cap: Option<u64>) -> u64 {
    grow(buttons, HashSet::from([0]), HashSet::from([0]), rounds, cap)
        .into_iter()
        .sum()
}

pub fn part1(buttons: &[Button]) -> String {
    sum_reachable(buttons, Some(3), None).to_string()
}

pub fn part2(buttons: &[Button]) -> String {
    sum_reachable(buttons, None, Some(9999)).to_string()
}

#[test]
fn test_day05() {
    let buttons = parse("[9] [*9] [/2] [1->9] [oct] [bksp]");

    assert_eq!(part1(&buttons), "4268");
    assert_eq!(part2(&buttons), "35332647");
}
