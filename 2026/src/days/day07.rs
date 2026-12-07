use itertools::Itertools;
use std::collections::{BTreeMap, HashMap};

pub enum Hint {
    At(i32, i32),
    From(i32, i32, String),
    Between(String, String),
}

fn pair(body: &str) -> (i32, i32) {
    let (x, y) = body.split_once(',').unwrap();
    (x.parse().unwrap(), y.parse().unwrap())
}

fn hint(line: &str) -> (String, Hint) {
    let (name, rest) = line.split_once(" is ").unwrap();

    let hint = match rest.split_once(' ') {
        Some(("at", at)) => {
            let (x, y) = pair(at);
            Hint::At(x, y)
        }
        Some(("between", mid)) => {
            let (a, b) = mid.split_once(" and ").unwrap();
            Hint::Between(a.to_string(), b.to_string())
        }
        Some((delta, from)) => {
            let (x, y) = pair(delta);
            let src = from.strip_prefix("from ").unwrap();
            Hint::From(x, y, src.to_string())
        }
        None => unreachable!(),
    };

    (name.to_string(), hint)
}

pub fn parse(input: &str) -> HashMap<String, Vec<Hint>> {
    input.lines().map(str::trim).map(hint).into_group_map()
}

fn spot(hints: &HashMap<String, Vec<Hint>>, name: &str) -> (i32, i32) {
    match &hints[name][0] {
        Hint::At(x, y) => (*x, *y),
        Hint::From(dx, dy, src) => {
            let (x, y) = spot(hints, src);
            (x + dx, y + dy)
        }
        Hint::Between(a, b) => {
            let (ax, ay) = spot(hints, a);
            let (bx, by) = spot(hints, b);
            ((ax + bx) / 2, (ay + by) / 2)
        }
    }
}

#[derive(Clone, Copy)]
struct Ratio {
    n: i64,
    d: i64,
}

fn gcd(a: i64, b: i64) -> i64 {
    match b {
        0 => a,
        _ => gcd(b, a % b),
    }
}

fn ratio(n: i64, d: i64) -> Ratio {
    let g = gcd(n.abs(), d.abs());
    let n = n / g;
    let d = d / g;

    Ratio {
        n: n * d.signum(),
        d: d.abs(),
    }
}

#[derive(Clone)]
struct Expr {
    c: Ratio,
    t: BTreeMap<String, Ratio>,
}

fn lit(n: i64) -> Expr {
    Expr {
        c: ratio(n, 1),
        t: BTreeMap::new(),
    }
}

fn sym(name: &str) -> Expr {
    Expr {
        c: ratio(0, 1),
        t: BTreeMap::from([(name.to_string(), ratio(1, 1))]),
    }
}

fn scale(expr: &Expr, k: Ratio) -> Expr {
    let mul = |c: Ratio| ratio(c.n * k.n, c.d * k.d);

    Expr {
        c: mul(expr.c),
        t: expr
            .t
            .iter()
            .map(|(name, coef)| (name.clone(), mul(*coef)))
            .filter(|(_, coef)| coef.n != 0)
            .collect(),
    }
}

fn add(a: &Expr, b: &Expr) -> Expr {
    let sum = |a: Ratio, b: Ratio| ratio(a.n * b.d + b.n * a.d, a.d * b.d);
    let t =
        a.t.iter()
            .chain(b.t.iter())
            .map(|(name, coef)| (name.clone(), *coef))
            .into_group_map()
            .into_iter()
            .map(|(name, coefs)| (name, coefs.into_iter().fold(ratio(0, 1), sum)))
            .filter(|(_, coef)| coef.n != 0)
            .collect();

    Expr {
        c: sum(a.c, b.c),
        t,
    }
}

type Bound = BTreeMap<String, Expr>;

fn apply(expr: &Expr, bound: &Bound) -> Expr {
    match expr.t.iter().find(|(name, _)| bound.contains_key(*name)) {
        None => expr.clone(),
        Some((name, coef)) => {
            let rest = Expr {
                c: expr.c,
                t: expr
                    .t
                    .iter()
                    .filter(|(other, _)| other != &name)
                    .map(|(other, coef)| (other.clone(), *coef))
                    .collect(),
            };

            apply(&add(&rest, &scale(&bound[name], *coef)), bound)
        }
    }
}

fn pin(expr: &Expr, bound: Bound) -> Bound {
    let expr = apply(expr, &bound);

    match expr.t.iter().next() {
        None => match expr.c.n == 0 {
            true => bound,
            false => panic!("inconsistent location"),
        },
        Some((name, coef)) => {
            let name = name.clone();
            let div = |a: Ratio| ratio(-a.n * coef.d, a.d * coef.n);
            let value = Expr {
                c: div(expr.c),
                t: expr
                    .t
                    .iter()
                    .filter(|(other, _)| other.as_str() != name)
                    .map(|(other, a)| (other.clone(), div(*a)))
                    .filter(|(_, a)| a.n != 0)
                    .collect(),
            };
            let bound = bound
                .into_iter()
                .chain([(name.clone(), value)])
                .collect::<Bound>();

            bound
                .iter()
                .map(|(key, expr)| {
                    let expr = expr
                        .t
                        .contains_key(&name)
                        .then(|| apply(expr, &bound))
                        .unwrap_or_else(|| expr.clone());

                    (key.clone(), expr)
                })
                .collect()
        }
    }
}

fn axis(name: &str, xy: char) -> String {
    format!("{name}{xy}")
}

fn relate(name: &str, hint: &Hint, bound: Bound) -> Bound {
    let (ex, ey) = match hint {
        Hint::At(x, y) => (lit(i64::from(*x)), lit(i64::from(*y))),
        Hint::From(dx, dy, src) => (
            add(&sym(&axis(src, 'x')), &lit(i64::from(*dx))),
            add(&sym(&axis(src, 'y')), &lit(i64::from(*dy))),
        ),
        Hint::Between(a, b) => (
            scale(&add(&sym(&axis(a, 'x')), &sym(&axis(b, 'x'))), ratio(1, 2)),
            scale(&add(&sym(&axis(a, 'y')), &sym(&axis(b, 'y'))), ratio(1, 2)),
        ),
    };

    let bound = pin(
        &add(&sym(&axis(name, 'x')), &scale(&ex, ratio(-1, 1))),
        bound,
    );

    pin(
        &add(&sym(&axis(name, 'y')), &scale(&ey, ratio(-1, 1))),
        bound,
    )
}

fn bind(hints: &HashMap<String, Vec<Hint>>) -> Bound {
    hints.iter().fold(BTreeMap::new(), |bound, (name, list)| {
        list.iter()
            .fold(bound, |bound, hint| relate(name, hint, bound))
    })
}

fn coord(bound: &Bound, name: &str) -> (i32, i32) {
    let x = apply(&sym(&axis(name, 'x')), bound);
    let y = apply(&sym(&axis(name, 'y')), bound);
    (x.c.n as i32, y.c.n as i32)
}

pub fn part1(hints: &HashMap<String, Vec<Hint>>) -> String {
    let (x, y) = spot(hints, "SHOVEL");
    format!("{x},{y}")
}

pub fn part2(hints: &HashMap<String, Vec<Hint>>) -> String {
    let (x, y) = coord(&bind(hints), "X");
    format!("{x},{y}")
}

#[test]
fn test_day07() {
    let hints = parse(
        "A is at 10606,13707
        B is +17,-161 from A
        C is -91,+60 from D
        E is at 10379,13888
        G is +0,-0 from H
        SHOVEL is between F and C
        F is at 9960,13817
        D is between E and B",
    );

    assert_eq!(part1(&hints), "10185,13797");
    // we can't really test part 2, since the example doesn't have an X
}
