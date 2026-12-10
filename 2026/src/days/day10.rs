use itertools::{iproduct, Itertools};
use std::collections::{BTreeMap, HashMap, HashSet};
use std::hash::Hash;

const DIRS: [(isize, isize); 4] = [(-1, 0), (1, 0), (0, -1), (0, 1)];

pub type Pos = (usize, usize);
pub type Grid = Vec<Vec<u8>>;

pub fn parse(input: &str) -> Vec<Grid> {
    input
        .lines()
        .map(str::trim)
        .chunk_by(|line| line.is_empty())
        .into_iter()
        .filter_map(|(empty, group)| {
            (!empty).then(|| group.map(|line| line.as_bytes().to_vec()).collect())
        })
        .collect()
}

fn is_open(grid: &Grid, (r, c): Pos) -> bool {
    grid.get(r)
        .and_then(|row| row.get(c))
        .is_some_and(|&tile| tile != b'#')
}

fn step(grid: &Grid, (r, c): Pos, (dr, dc): (isize, isize)) -> Option<Pos> {
    let next = (r.checked_add_signed(dr)?, c.checked_add_signed(dc)?);
    is_open(grid, next).then_some(next)
}

fn positions(grid: &Grid, tile: u8) -> Vec<Pos> {
    iproduct!(0..grid.len(), 0..grid[0].len())
        .filter(|&(r, c)| grid[r][c] == tile)
        .collect()
}

fn layer_get<K: Eq + Hash, V: Copy>(layers: &[HashMap<K, V>], key: &K) -> Option<V> {
    layers.iter().find_map(|layer| layer.get(key).copied())
}

fn layer_push<K: Eq + Hash, V>(
    layers: Vec<HashMap<K, V>>,
    chunk: HashMap<K, V>,
) -> Vec<HashMap<K, V>> {
    if chunk.is_empty() {
        return layers;
    }

    let (acc, pending) = layers.into_iter().fold(
        (Vec::new(), Some(chunk)),
        |(acc, pending), layer| match pending {
            Some(c) if layer.len() <= c.len() * 2 => {
                let merged: HashMap<_, _> = layer.into_iter().chain(c).collect();
                (acc, Some(merged))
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

fn walk_dists(
    grid: &Grid,
    layers: Vec<HashMap<Pos, u64>>,
    edge: Vec<Pos>,
    depth: u64,
) -> HashMap<Pos, u64> {
    let next: HashMap<_, _> = edge
        .iter()
        .cartesian_product(DIRS)
        .filter_map(|(&pos, dir)| step(grid, pos, dir))
        .filter(|pos| layer_get(&layers, pos).is_none())
        .map(|pos| (pos, depth))
        .collect();

    match next.is_empty() {
        true => layers.into_iter().flatten().collect(),
        false => {
            let next_edge = next.keys().copied().collect();
            walk_dists(grid, layer_push(layers, next), next_edge, depth + 1)
        }
    }
}

fn bfs_dists(grid: &Grid, starts: Vec<Pos>) -> HashMap<Pos, u64> {
    let init = starts.iter().map(|&pos| (pos, 0)).collect();
    walk_dists(grid, vec![init], starts, 1)
}

fn components(grid: &Grid, robots: &[Pos]) -> Vec<(Vec<Pos>, Vec<Pos>)> {
    robots
        .iter()
        .fold(
            (HashSet::new(), Vec::new()),
            |(seen, comps), &robot| match seen.contains(&robot) {
                true => (seen, comps),
                false => {
                    let reachable = bfs_dists(grid, vec![robot]);
                    let group = robots
                        .iter()
                        .copied()
                        .filter(|pos| reachable.contains_key(pos))
                        .collect();
                    let tiles: Vec<_> = reachable.into_keys().collect();
                    let next_seen = seen.into_iter().chain(tiles.iter().copied()).collect();
                    (
                        next_seen,
                        comps.into_iter().chain([(tiles, group)]).collect(),
                    )
                }
            },
        )
        .1
}

fn bfs_multi(grid: &Grid, seen: HashSet<Vec<Pos>>, edge: Vec<Vec<Pos>>, depth: u64) -> u64 {
    if edge
        .iter()
        .any(|state| state.iter().all(|&(r, c)| grid[r][c] == b'S'))
    {
        return depth;
    }

    let next: Vec<_> = edge
        .iter()
        .flat_map(|state| {
            (0..state.len()).flat_map(move |i| {
                DIRS.into_iter().filter_map(move |dir| {
                    let moved = step(grid, state[i], dir)?;
                    (!state.contains(&moved)).then(|| {
                        state
                            .iter()
                            .enumerate()
                            .map(|(j, &pos)| if j == i { moved } else { pos })
                            .sorted_unstable()
                            .collect()
                    })
                })
            })
        })
        .filter(|state| !seen.contains(state))
        .unique()
        .collect();

    bfs_multi(
        grid,
        seen.into_iter().chain(next.iter().cloned()).collect(),
        next,
        depth + 1,
    )
}

fn region_part1(grid: &Grid) -> u64 {
    let dists = bfs_dists(grid, positions(grid, b'S'));
    let robots = positions(grid, b'@');

    components(grid, &robots)
        .into_iter()
        .map(|(_, group)| match group.len() {
            1 => dists[&group[0]],
            _ => {
                let start: Vec<_> = group.into_iter().sorted_unstable().collect();
                bfs_multi(grid, HashSet::from([start.clone()]), vec![start], 0)
            }
        })
        .sum()
}

struct RobotSpec {
    mask: u128,
    shift: u32,
    moves: Vec<[u16; 4]>,
    h: Vec<u64>,
}

fn advance(specs: &[RobotSpec], state: u128, dir: usize) -> (u128, u64) {
    specs.iter().fold((0u128, 0u64), |(acc, h_max), spec| {
        let id = ((state >> spec.shift) & spec.mask) as usize;
        let next = spec.moves[id][dir];
        (
            acc | ((next as u128) << spec.shift),
            h_max.max(spec.h[next as usize]),
        )
    })
}

fn merge_open(
    open: BTreeMap<u64, Vec<(u128, u64)>>,
    skip: u64,
    added: HashMap<u64, Vec<(u128, u64)>>,
) -> BTreeMap<u64, Vec<(u128, u64)>> {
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

fn astar(
    specs: &[RobotSpec],
    open: BTreeMap<u64, Vec<(u128, u64)>>,
    best: Vec<HashMap<u128, u64>>,
) -> u64 {
    let (&f, layer) = open.first_key_value().expect("no path to shelters");

    let active: Vec<_> = layer
        .iter()
        .copied()
        .filter(|(state, g)| layer_get(&best, state) == Some(*g))
        .unique_by(|&(state, _)| state)
        .collect();

    if active.iter().any(|&(_, g)| g == f) {
        return f;
    }

    let candidates: Vec<_> = active
        .iter()
        .copied()
        .cartesian_product(0..4)
        .map(|((state, g), dir)| {
            let (next, h) = advance(specs, state, dir);
            (next, (g + 1, h))
        })
        .into_grouping_map()
        .min()
        .into_iter()
        .filter(|(next, (g, _))| layer_get(&best, next).is_none_or(|prev| *g < prev))
        .map(|(next, (g, h))| (next, g, h))
        .collect();

    let added = candidates
        .iter()
        .map(|&(next, g, h)| (g + h, (next, g)))
        .into_group_map();

    let next_open = merge_open(open, f, added);
    let improved = candidates
        .into_iter()
        .map(|(next, g, _)| (next, g))
        .collect();

    astar(specs, next_open, layer_push(best, improved))
}

fn region_part2(grid: &Grid) -> u64 {
    let dists = bfs_dists(grid, positions(grid, b'S'));
    let robots = positions(grid, b'@');

    let robot_tables: Vec<_> = components(grid, &robots)
        .into_iter()
        .flat_map(|(tiles, group)| {
            let id_of: HashMap<_, _> = tiles
                .iter()
                .enumerate()
                .map(|(i, &pos)| (pos, i as u16))
                .collect();

            let moves: Vec<_> = tiles
                .iter()
                .map(|&pos| {
                    DIRS.map(|dir| {
                        step(grid, pos, dir)
                            .map(|next| id_of[&next])
                            .unwrap_or_else(|| id_of[&pos])
                    })
                })
                .collect();

            let h: Vec<_> = tiles.iter().map(|pos| dists[pos]).collect();

            group
                .into_iter()
                .map(move |pos| (moves.clone(), h.clone(), id_of[&pos]))
        })
        .collect();

    let (specs, start, h0, _) = robot_tables.into_iter().fold(
        (Vec::new(), 0u128, 0u64, 0u32),
        |(specs, start, h_max, shift), (moves, h, start_id)| {
            let bits = (usize::BITS - moves.len().saturating_sub(1).leading_zeros()).max(1);
            let h0 = h_max.max(h[start_id as usize]);
            let spec = RobotSpec {
                mask: (1u128 << bits) - 1,
                shift,
                moves,
                h,
            };
            (
                specs.into_iter().chain([spec]).collect(),
                start | ((start_id as u128) << shift),
                h0,
                shift + bits,
            )
        },
    );

    astar(
        &specs,
        BTreeMap::from([(h0, vec![(start, 0)])]),
        vec![HashMap::from([(start, 0)])],
    )
}

fn solve(regions: &[Grid], region: fn(&Grid) -> u64) -> String {
    regions.iter().map(region).product::<u64>().to_string()
}

pub fn part1(regions: &[Grid]) -> String {
    solve(regions, region_part1)
}

pub fn part2(regions: &[Grid]) -> String {
    solve(regions, region_part2)
}

#[test]
fn test_day10() {
    let example = "\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################";

    let regions = parse(example);
    assert_eq!(part1(&regions), "48384");
    assert_eq!(part2(&regions), "11424");
}
