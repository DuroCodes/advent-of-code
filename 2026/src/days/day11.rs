use itertools::Itertools;

#[derive(Clone, Copy)]
pub enum Op {
    Add(i64),
    SubFrom(i64),
}

#[derive(Clone, Copy)]
pub enum Cond {
    Lt(i64),
    Gt(i64),
}

pub struct Insn {
    op: Op,
    cond: Option<Cond>,
}

fn parse_op(expr: &str) -> Op {
    let rhs = expr.trim().strip_prefix("acc = ").unwrap();

    rhs.strip_prefix("acc + ")
        .map(|x| Op::Add(x.parse().unwrap()))
        .unwrap_or_else(|| Op::SubFrom(rhs.strip_suffix(" - acc").unwrap().parse().unwrap()))
}

fn parse_cond(cond: &str) -> Cond {
    let rhs = cond.trim();

    rhs.strip_prefix("acc < ")
        .map(|y| Cond::Lt(y.parse().unwrap()))
        .unwrap_or_else(|| Cond::Gt(rhs.strip_prefix("acc > ").unwrap().parse().unwrap()))
}

fn parse_insn(line: &str) -> Insn {
    match line.trim().split_once(" if ") {
        Some((expr, cond)) => Insn {
            op: parse_op(expr),
            cond: Some(parse_cond(cond)),
        },
        None => Insn {
            op: parse_op(line),
            cond: None,
        },
    }
}

pub fn parse(input: &str) -> Vec<Insn> {
    input
        .lines()
        .filter(|line| !line.trim().is_empty())
        .map(parse_insn)
        .collect()
}

fn applies(cond: Option<Cond>, acc: i64) -> bool {
    match cond {
        None => true,
        Some(Cond::Lt(y)) => acc < y,
        Some(Cond::Gt(y)) => acc > y,
    }
}

fn step(acc: i64, insn: &Insn) -> i64 {
    match applies(insn.cond, acc) {
        false => acc,
        true => match insn.op {
            Op::Add(x) => acc + x,
            Op::SubFrom(x) => x - acc,
        },
    }
}

fn preimage((a, b): (i64, i64), op: Op) -> (i64, i64) {
    match op {
        Op::Add(x) => (a - x, b - x),
        Op::SubFrom(x) => (x - b, x - a),
    }
}

fn invert_interval(interval: (i64, i64), insn: &Insn) -> [(i64, i64); 2] {
    let (a, b) = interval;
    let (pa, pb) = preimage(interval, insn.op);

    match insn.cond {
        None => [(pa, pb), (1, 0)],
        Some(Cond::Lt(y)) => [(a.max(y), b), (pa, pb.min(y - 1))],
        Some(Cond::Gt(y)) => [(a, b.min(y)), (pa.max(y + 1), pb)],
    }
}

fn step_back(intervals: Vec<(i64, i64)>, insn: &Insn) -> Vec<(i64, i64)> {
    intervals
        .into_iter()
        .flat_map(|iv| invert_interval(iv, insn))
        .filter(|&(a, b)| a <= b)
        .sorted_unstable()
        .coalesce(|(a1, b1), (a2, b2)| match a2 <= b1.saturating_add(1) {
            true => Ok((a1, b1.max(b2))),
            false => Err(((a1, b1), (a2, b2))),
        })
        .collect()
}

pub fn part1(insns: &[Insn]) -> String {
    insns.iter().fold(2026, step).to_string()
}

pub fn part2(insns: &[Insn]) -> String {
    insns
        .iter()
        .rev()
        .fold(vec![(2026, 2026)], step_back)
        .into_iter()
        .map(|(a, b)| (b - a + 1) as u64)
        .sum::<u64>()
        .to_string()
}

#[test]
fn test_day11() {
    let insns = parse(
        "acc = acc + 48 if acc < 460
        acc = 1538 - acc
        acc = 2109 - acc if acc > 1055
        acc = acc + 513
        acc = acc + -8 if acc > 1554
        acc = 3937 - acc
        acc = 4773 - acc if acc > 2385
        acc = acc + 1 if acc > 2380
        acc = 4765 - acc if acc < 2382
        acc = acc + -1 if acc < 2384
        acc = 4769 - acc if acc < 2385
        acc = acc + -359",
    );

    assert_eq!(part1(&insns), "3545");
    assert_eq!(part2(&insns), "40");
}
