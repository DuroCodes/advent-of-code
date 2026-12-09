const PIPES: [(u8, u8, u64); 6] = [
    (b'|', 0b0101, 2),
    (b'-', 0b1010, 3),
    (b'F', 0b0110, 5),
    (b'7', 0b1100, 7),
    (b'L', 0b0011, 11),
    (b'J', 0b1001, 13),
];

const DIRS: [(isize, isize, u8); 4] = [
    (-1, 0, 0b0001),
    (0, 1, 0b0010),
    (1, 0, 0b0100),
    (0, -1, 0b1000),
];

fn tile_mask(tile: u8) -> u8 {
    PIPES
        .iter()
        .position(|&(shape, _, _)| shape == tile)
        .map(|i| 1 << i)
        .unwrap_or(match tile {
            b'.' => (1 << PIPES.len()) - 1,
            _ => 0,
        })
}

pub fn parse(input: &str) -> Vec<Vec<u8>> {
    input
        .lines()
        .map(|line| line.bytes().map(tile_mask).collect())
        .collect()
}

fn candidates(mask: u8) -> impl Iterator<Item = (usize, u8)> {
    PIPES
        .iter()
        .enumerate()
        .filter(move |(i, _)| mask & (1 << i) != 0)
        .map(|(i, &(_, bits, _))| (i, bits))
}

fn open(mask: u8) -> u8 {
    candidates(mask).fold(0, |acc, (_, bits)| acc | bits)
}

fn forced(mask: u8) -> u8 {
    match mask {
        0 => 0,
        mask => candidates(mask).fold(0b1111, |acc, (_, bits)| acc & bits),
    }
}

fn opposite(dir: u8) -> u8 {
    match dir < 4 {
        true => dir << 2,
        false => dir >> 2,
    }
}

fn step(r: usize, c: usize, dr: isize, dc: isize) -> Option<(usize, usize)> {
    Some((r.checked_add_signed(dr)?, c.checked_add_signed(dc)?))
}

fn neighbor(masks: &[Vec<u8>], r: usize, c: usize, dr: isize, dc: isize) -> u8 {
    step(r, c, dr, dc)
        .and_then(|(rr, cc)| masks.get(rr)?.get(cc).copied())
        .unwrap_or(0)
}

fn bounds(masks: &[Vec<u8>], r: usize, c: usize) -> (u8, u8) {
    DIRS.iter().fold((0, 0), |(need, allow), &(dr, dc, dir)| {
        let near = neighbor(masks, r, c, dr, dc);
        let back = opposite(dir);
        let must = u8::from(forced(near) & back != 0) * dir;
        let can = u8::from(open(near) & back != 0) * dir;

        (need | must, allow | can)
    })
}

fn step_dir((r, c): (usize, usize), dir: u8) -> Option<(usize, usize)> {
    let &(dr, dc, _) = DIRS.iter().find(|&&(_, _, bit)| bit == dir)?;
    step(r, c, dr, dc)
}

fn next_link(link: &[Vec<u8>], (r, c): (usize, usize), from: u8) -> Option<((usize, usize), u8)> {
    DIRS.iter().find_map(|&(dr, dc, bit)| {
        if link[r][c] & bit == 0 || bit == from {
            return None;
        }

        Some((step(r, c, dr, dc)?, opposite(bit)))
    })
}

fn trace(
    link: &[Vec<u8>],
    start: (usize, usize),
    pos: (usize, usize),
    from: u8,
    len: usize,
    total: usize,
) -> Option<(usize, usize)> {
    if pos == start || len >= total {
        return None;
    }

    match next_link(link, pos, from) {
        Some((next, back)) => trace(link, start, next, back, len + 1, total),
        None => Some(pos),
    }
}

fn forbid_dir(link: &[Vec<u8>], pos: (usize, usize), have: u8, total: usize) -> u8 {
    if have == 0 {
        return 0;
    }

    let Some(first) = step_dir(pos, have) else {
        return 0;
    };

    let Some(end) = trace(link, pos, first, opposite(have), 2, total) else {
        return 0;
    };

    DIRS.iter()
        .find_map(|&(dr, dc, dir)| {
            (dir != have && step(pos.0, pos.1, dr, dc) == Some(end)).then_some(dir)
        })
        .unwrap_or(0)
}

fn retain(masks: &[Vec<u8>], loop_check: Option<(&[Vec<u8>], usize)>, r: usize, c: usize) -> u8 {
    let mask = masks[r][c];
    if mask.count_ones() <= 1 {
        return mask;
    }

    let (need, allow) = bounds(masks, r, c);
    let forbid = loop_check.map_or(0, |(link, total)| {
        forbid_dir(link, (r, c), forced(mask), total)
    });

    let allow = allow & !forbid;

    candidates(mask)
        .filter(|&(_, bits)| bits & need == need && bits & allow == bits)
        .fold(0, |acc, (i, _)| acc | (1 << i))
}

fn solve(masks: Vec<Vec<u8>>, total: Option<usize>) -> Vec<Vec<u8>> {
    let link = total.map(|_| {
        masks
            .iter()
            .map(|row| row.iter().map(|&mask| forced(mask)).collect())
            .collect::<Vec<_>>()
    });

    let next = (0..masks.len())
        .map(|r| {
            (0..masks[r].len())
                .map(|c| retain(&masks, link.as_deref().zip(total), r, c))
                .collect()
        })
        .collect();

    match next == masks {
        true => masks,
        false => solve(next, total),
    }
}

fn cost(masks: &[Vec<u8>]) -> u64 {
    masks
        .iter()
        .enumerate()
        .flat_map(|(r, row)| {
            row.iter().enumerate().filter_map(move |(c, &mask)| {
                let price = PIPES
                    .iter()
                    .enumerate()
                    .find_map(|(i, &(_, _, price))| (mask == 1 << i).then_some(price))?;

                Some(price * (1 + r as u64 + 1000 * c as u64))
            })
        })
        .sum()
}

pub fn part1(board: &[Vec<u8>]) -> String {
    cost(&solve(board.to_vec(), None)).to_string()
}

pub fn part2(board: &[Vec<u8>]) -> String {
    let total = board.iter().flatten().filter(|&&mask| mask != 0).count();
    let masks = solve(board.to_vec(), None);

    cost(&solve(masks, Some(total))).to_string()
}

#[test]
fn test_day09() {
    let board = parse("...#..\n......\nF...F.\nL..7..\n......\n...#..");

    assert_eq!(part1(&board), "290521");
    assert_eq!(part2(&board), "662985");
}
