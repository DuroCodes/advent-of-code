use itertools::Itertools;
use std::collections::{BTreeMap, HashMap, HashSet};

const DIRS: [(isize, isize, usize); 4] = [(-1, 0, 1), (1, 0, 0), (0, -1, 3), (0, 1, 2)];

type Matrix = [[Option<u64>; 4]; 4];

pub struct Room {
    rec: Vec<Vec<usize>>,
    mun: Vec<Vec<u8>>,
}

pub struct Workshop {
    start: usize,
    rooms: Vec<Room>,
}

pub fn parse(input: &str) -> Workshop {
    let raw: Vec<_> = input
        .split("Room ")
        .skip(1)
        .map(|block| {
            let lines: Vec<_> = block
                .lines()
                .map(str::trim)
                .filter(|line| !line.is_empty())
                .collect();
            let name = lines[0].as_bytes()[1];
            let body = &lines[1..];
            let n = body.len() / 2;
            (name, body[..n].to_vec(), body[n..].to_vec())
        })
        .collect();

    let id_of: HashMap<_, _> = raw
        .iter()
        .enumerate()
        .map(|(i, &(name, _, _))| (name, i))
        .collect();

    let rooms = raw
        .into_iter()
        .map(|(_, rec, mun)| Room {
            rec: rec
                .into_iter()
                .map(|line| line.bytes().map(|b| id_of[&b]).collect())
                .collect(),
            mun: mun.into_iter().map(|line| line.bytes().collect()).collect(),
        })
        .collect();

    Workshop {
        start: id_of[&b'T'],
        rooms,
    }
}

fn doors(n: usize) -> [(usize, usize); 4] {
    let m = n / 2;
    [(0, m), (n - 1, m), (m, 0), (m, n - 1)]
}

fn step_grid(grid: &[Vec<u8>], r: usize, c: usize, dr: isize, dc: isize) -> Option<(usize, usize)> {
    let nr = r.checked_add_signed(dr)?;
    let nc = c.checked_add_signed(dc)?;
    (grid.get(nr).and_then(|row| row.get(nc)) == Some(&b'.')).then_some((nr, nc))
}

fn bfs_grid(
    grid: &[Vec<u8>],
    seen: HashMap<(usize, usize), u64>,
    edge: Vec<(usize, usize)>,
    depth: u64,
) -> HashMap<(usize, usize), u64> {
    let next: Vec<_> = edge
        .iter()
        .cartesian_product(DIRS)
        .filter_map(|(&(r, c), (dr, dc, _))| step_grid(grid, r, c, dr, dc))
        .filter(|pos| !seen.contains_key(pos))
        .unique()
        .collect();

    match next.is_empty() {
        true => seen,
        false => bfs_grid(
            grid,
            seen.into_iter()
                .chain(next.iter().map(|&pos| (pos, depth)))
                .collect(),
            next,
            depth + 1,
        ),
    }
}

fn mun_matrix(mun: &[Vec<u8>]) -> Matrix {
    let ports = doors(mun.len());
    ports.map(|src| {
        let dists = bfs_grid(mun, HashMap::from([(src, 0)]), vec![src], 1);
        ports.map(|dst| (dst != src).then(|| dists.get(&dst).copied()).flatten())
    })
}

fn closed_has(layers: &[HashSet<usize>], node: &usize) -> bool {
    layers.iter().any(|layer| layer.contains(node))
}

fn closed_push(layers: Vec<HashSet<usize>>, chunk: HashSet<usize>) -> Vec<HashSet<usize>> {
    if chunk.is_empty() {
        return layers;
    }

    let (acc, pending) = layers.into_iter().fold(
        (Vec::new(), Some(chunk)),
        |(acc, pending), layer| match pending {
            Some(c) if layer.len() <= c.len() * 2 => {
                (acc, Some(layer.into_iter().chain(c).collect()))
            }
            Some(c) => (acc.into_iter().chain([c, layer]).collect(), None),
            None => (acc.into_iter().chain([layer]).collect(), None),
        },
    );

    match pending {
        Some(c) => acc.into_iter().chain([c]).collect(),
        None => acc,
    }
}

fn merge_open(
    open: BTreeMap<u64, Vec<usize>>,
    skip: u64,
    added: HashMap<u64, Vec<usize>>,
) -> BTreeMap<u64, Vec<usize>> {
    let rest: BTreeMap<_, _> = open
        .into_iter()
        .filter(|&(key, _)| key != skip)
        .map(|(key, bucket)| match added.get(&key) {
            Some(extra) => (
                key,
                bucket.into_iter().chain(extra.iter().copied()).collect(),
            ),
            None => (key, bucket),
        })
        .collect();

    let new_buckets: Vec<_> = added
        .iter()
        .filter(|&(key, _)| !rest.contains_key(key))
        .map(|(&key, bucket)| (key, bucket.clone()))
        .collect();

    rest.into_iter().chain(new_buckets).collect()
}

fn dijkstra(
    rec: &[Vec<usize>],
    sub_dists: &[Matrix],
    targets: &[(usize, usize, usize); 4],
    open: BTreeMap<u64, Vec<usize>>,
    closed: Vec<HashSet<usize>>,
    found: [Option<u64>; 4],
) -> [Option<u64>; 4] {
    let n = rec.len();
    let Some((&d, layer)) = open.first_key_value() else {
        return found;
    };

    let active: Vec<_> = layer
        .iter()
        .copied()
        .filter(|node| !closed_has(&closed, node))
        .unique()
        .collect();

    let next_closed = closed_push(closed, active.iter().copied().collect());

    let transitions: Vec<_> = active
        .iter()
        .copied()
        .cartesian_product(0..4)
        .filter_map(|(node, p_out)| {
            let cell = node / 4;
            let (r, c, p_in) = (cell / n, cell % n, node % 4);
            let w = sub_dists[rec[r][c]][p_in][p_out]?;
            Some((r, c, p_out, d + w))
        })
        .collect();

    let next_found = transitions.iter().fold(found, |fa, &(r, c, p_out, dist)| {
        match targets.iter().position(|&t| t == (r, c, p_out)) {
            Some(ti) if fa[ti].is_none_or(|prev| dist < prev) => {
                std::array::from_fn(|k| if k == ti { Some(dist) } else { fa[k] })
            }
            _ => fa,
        }
    });

    let added = transitions
        .into_iter()
        .filter_map(|(r, c, p_out, dist)| {
            let (dr, dc, next_in) = DIRS[p_out];
            let nr = r.checked_add_signed(dr)?;
            let nc = c.checked_add_signed(dc)?;
            (nr < n && nc < n).then_some((nr, nc, next_in, dist + 1))
        })
        .map(|(nr, nc, next_in, dist)| (dist, (nr * n + nc) * 4 + next_in))
        .filter(|(_, node)| !closed_has(&next_closed, node))
        .into_group_map();

    dijkstra(
        rec,
        sub_dists,
        targets,
        merge_open(open, d, added),
        next_closed,
        next_found,
    )
}

fn solve_port(room: &Room, dists: &[Matrix], p_start: usize) -> [Option<u64>; 4] {
    let n = room.rec.len();
    let ports = doors(n);
    let targets: [(usize, usize, usize); 4] = std::array::from_fn(|p| (ports[p].0, ports[p].1, p));
    let (sr, sc, sp) = targets[p_start];
    let res = dijkstra(
        &room.rec,
        dists,
        &targets,
        BTreeMap::from([(0, vec![(sr * n + sc) * 4 + sp])]),
        Vec::new(),
        [None; 4],
    );
    std::array::from_fn(|p_end| (p_end != p_start).then(|| res[p_end]).flatten())
}

fn step_level(rooms: &[Room], dists: Vec<Matrix>) -> Vec<Matrix> {
    rooms
        .iter()
        .map(|room| std::array::from_fn(|p_start| solve_port(room, &dists, p_start)))
        .collect()
}

pub fn part1(workshop: &Workshop) -> String {
    let init: Vec<_> = workshop
        .rooms
        .iter()
        .map(|room| mun_matrix(&room.mun))
        .collect();

    let lvl8 = (0..8).fold(init, |dists, _| step_level(&workshop.rooms, dists));
    solve_port(&workshop.rooms[workshop.start], &lvl8, 2)[3]
        .unwrap()
        .to_string()
}

pub fn part2(_workshop: &Workshop) -> String {
    "0".to_string()
}

#[test]
fn test_day12() {
    let example = r#"Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##"#;

    let workshop = parse(example);
    assert_eq!(part1(&workshop), "19472200");
}
