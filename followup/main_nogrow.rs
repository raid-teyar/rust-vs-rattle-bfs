// BFS shortest-path maze solver: one file, built unchanged by rustc and by Rattle.
// Deterministic: mazes come from a fixed-seed integer LCG; the result is a checksum.
// The file name ends in .rs, so Rattle reads it in its Rust dialect with no attribute.

const W: usize = 64;
const H: usize = 64;
const CELLS: usize = W * H;
const MAZES: usize = 64;
const ITERS: usize = 60000;
const MODULUS: u64 = 1000000007;

struct Lcg {
    state: u64,
}

impl Lcg {
    // state stays below 2^31, so state * 1103515245 stays below 2^62: no overflow.
    fn next(&mut self) -> u64 {
        self.state = (self.state * 1103515245 + 12345) % 2147483648;
        self.state / 65536
    }
}

// One byte per cell: 1 is a wall, 0 is open. About 30% walls; both corners are forced open.
fn make_mazes(rng: &mut Lcg) -> Vec<u8> {
    let mut mazes: Vec<u8> = Vec::with_capacity(MAZES * CELLS);
    let mut i = 0;
    while i < MAZES * CELLS {
        let wall = if rng.next() % 100 < 30 { 1 } else { 0 };
        mazes.push(wall);
        i += 1;
    }
    let mut m = 0;
    while m < MAZES {
        mazes[m * CELLS] = 0;
        mazes[m * CELLS + CELLS - 1] = 0;
        m += 1;
    }
    mazes
}

// Shortest path length in steps from the top-left to the bottom-right cell, or -1 if there is none.
// `base` is where this maze starts in `mazes`. `dist` and `queue` are scratch space reused by every call.
fn bfs(mazes: &[u8], base: usize, dist: &mut Vec<i32>, queue: &mut [usize]) -> i32 {
    let mut i = 0;
    while i < CELLS {
        dist[i] = -1;
        i += 1;
    }
    let mut tail: usize = 0;
    queue[tail] = 0;
    tail += 1;
    dist[0] = 0;
    let goal = CELLS - 1;
    let mut head = 0;
    while head < tail {
        let cur = queue[head];
        head += 1;
        let d = dist[cur];
        if cur == goal {
            return d;
        }
        let y = cur / W;
        let x = cur % W;
        if y > 0 {
            let n = cur - W;
            if mazes[base + n] == 0 && dist[n] < 0 {
                dist[n] = d + 1;
                queue[tail] = n;
                tail += 1;
            }
        }
        if y + 1 < H {
            let n = cur + W;
            if mazes[base + n] == 0 && dist[n] < 0 {
                dist[n] = d + 1;
                queue[tail] = n;
                tail += 1;
            }
        }
        if x > 0 {
            let n = cur - 1;
            if mazes[base + n] == 0 && dist[n] < 0 {
                dist[n] = d + 1;
                queue[tail] = n;
                tail += 1;
            }
        }
        if x + 1 < W {
            let n = cur + 1;
            if mazes[base + n] == 0 && dist[n] < 0 {
                dist[n] = d + 1;
                queue[tail] = n;
                tail += 1;
            }
        }
    }
    -1
}

fn main() {
    let mut rng = Lcg { state: 12345 };
    let mazes = make_mazes(&mut rng);
    let mut dist: Vec<i32> = vec![-1; CELLS];
    let mut queue: Vec<usize> = vec![0; CELLS];
    let mut checksum: u64 = 0;
    let mut unreachable: u64 = 0;
    let mut iter = 0;
    while iter < ITERS {
        let r = bfs(&mazes, (iter % MAZES) * CELLS, &mut dist, &mut queue);
        if r < 0 {
            unreachable += 1;
        }
        checksum = (checksum * 31 + (r + 1) as u64) % MODULUS;
        iter += 1;
    }
    println!("checksum {} (runs {}, unreachable {})", checksum, ITERS, unreachable);
}
