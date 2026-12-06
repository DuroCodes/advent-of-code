use itertools::Itertools;
use std::collections::HashMap;

type Lights = HashMap<u32, Vec<u32>>;
type Pos = HashMap<(i32, i32), u32>;

fn links(line: &str) -> impl Iterator<Item = (u32, u32)> + '_ {
    let (id, rest) = line.split_once('-').unwrap();
    let id = id.parse().unwrap();

    rest.split(',').flat_map(move |other| {
        let other = other.parse().unwrap();
        [(id, other), (other, id)]
    })
}

pub fn parse(input: &str) -> Lights {
    input
        .lines()
        .flat_map(links)
        .into_group_map()
        .into_iter()
        .map(|(id, neighbors)| (id, neighbors.into_iter().unique().collect()))
        .collect()
}

fn walk(lights: &Lights, dist: HashMap<u32, u32>, edge: Vec<u32>, depth: u32) -> HashMap<u32, u32> {
    let next: Vec<u32> = edge
        .iter()
        .flat_map(|id| &lights[id])
        .copied()
        .filter(|id| !dist.contains_key(id))
        .unique()
        .collect();

    match next.is_empty() {
        true => dist,
        false => walk(
            lights,
            dist.into_iter()
                .chain(next.iter().map(|&id| (id, depth)))
                .collect(),
            next,
            depth + 1,
        ),
    }
}

fn shared(lights: &Lights, left: u32, down: u32, skip: u32) -> Option<u32> {
    lights[&left]
        .iter()
        .copied()
        .find(|&next| next != skip && lights[&down].contains(&next))
}

fn free(lights: &Lights, pos: &Pos, id: u32) -> Option<u32> {
    lights[&id]
        .iter()
        .copied()
        .find(|&next| !pos.values().any(|placed| *placed == next))
}

fn fill(lights: &Lights, pos: Pos, s: i32) -> Pos {
    let count = pos.len();
    let interior: Vec<_> = (1..s)
        .filter_map(|x| {
            let y = s - x;
            let left = *pos.get(&(x - 1, y))?;
            let down = *pos.get(&(x, y - 1))?;
            let back = *pos.get(&(x - 1, y - 1))?;

            shared(lights, left, down, back).map(|id| ((x, y), id))
        })
        .collect();

    let pos: Pos = pos.into_iter().chain(interior).collect();
    let axes: Vec<_> = [(1, 0), (0, 1)]
        .into_iter()
        .filter_map(|(dx, dy)| {
            let at = *pos.get(&((s - 1) * dx, (s - 1) * dy))?;

            free(lights, &pos, at).map(|id| ((s * dx, s * dy), id))
        })
        .collect();

    let pos: Pos = pos.into_iter().chain(axes).collect();

    match pos.len() == lights.len() || pos.len() == count {
        true => pos,
        false => fill(lights, pos, s + 1),
    }
}

fn layout(lights: &Lights) -> HashMap<u32, (i32, i32)> {
    let (&corner, neighbors) = lights.iter().find(|(_, next)| next.len() == 2).unwrap();
    let (right, down) = neighbors.iter().copied().collect_tuple().unwrap();

    fill(
        lights,
        HashMap::from([((0, 0), corner), ((1, 0), right), ((0, 1), down)]),
        2,
    )
    .into_iter()
    .map(|(coord, id)| (id, coord))
    .collect()
}

fn turn((x, y): (i32, i32), kind: usize) -> (i32, i32) {
    match kind {
        0 => (x, y),
        1 => (-y, x),
        2 => (-x, -y),
        3 => (y, -x),
        4 => (x, -y),
        5 => (-x, y),
        6 => (y, x),
        _ => (-y, -x),
    }
}

fn shift(at: &HashMap<u32, (i32, i32)>, anchors: [(u32, (i32, i32)); 3]) -> (i32, i32, usize) {
    (0..8)
        .find_map(|kind| {
            let (id, (gx, gy)) = anchors[0];
            let (x, y) = turn(at[&id], kind);
            let slide = (gx - x, gy - y);

            let fits = anchors.iter().all(|&(id, (gx, gy))| {
                let (x, y) = turn(at[&id], kind);
                (x + slide.0, y + slide.1) == (gx, gy)
            });

            fits.then_some((slide.0, slide.1, kind))
        })
        .unwrap()
}

fn coord(lights: &Lights, anchors: [(u32, (i32, i32)); 3], id: u32) -> String {
    let at = layout(lights);
    let (dx, dy, kind) = shift(&at, anchors);
    let (x, y) = turn(at[&id], kind);

    format!("{},{}", x + dx, y + dy)
}

pub fn part1(lights: &Lights) -> String {
    let reach: Vec<_> = lights
        .iter()
        .filter(|(_, neighbors)| neighbors.len() == 2)
        .map(|(&id, _)| walk(lights, HashMap::from([(id, 0)]), vec![id], 1))
        .collect();

    lights
        .keys()
        .copied()
        .find(|&id| reach.iter().all(|dist| dist[&id] == reach[0][&id]))
        .unwrap()
        .to_string()
}

pub fn part2(lights: &Lights) -> String {
    coord(lights, [(1, (47, 30)), (2, (29, 59)), (3, (56, 35))], 2026)
}

#[test]
fn test_day06() {
    let lights = parse("7-8\n6-9,8\n1-4,6\n5-7,6,2\n9-2,4\n3-1\n8-3");

    assert_eq!(part1(&lights), "6");
    assert_eq!(
        coord(&lights, [(1, (11, 20)), (2, (10, 22)), (3, (12, 20))], 7),
        "12,22"
    );
}
