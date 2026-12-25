// Exact deterministic event counter for the exact same BFS workload (src/main.rs).
// Prints the same checksum plus exact counts of every loop iteration, branch, and push.

const W: usize = 64;
const H: usize = 64;
const CELLS: usize = W * H;
const MAZES: usize = 64;
const ITERS: usize = 60000;
const MODULUS: u64 = 1000000007;

struct Lcg { state: u64 }
impl Lcg {
    fn next(&mut self) -> u64 {
        self.state = (self.state * 1103515245 + 12345) % 2147483648;
        self.state / 65536
    }
}

#[derive(Default)]
struct Stats {
    popped: u64,
    goal_hits: u64,
    up_in_bounds: u64, up_open: u64, up_push: u64,
    down_in_bounds: u64, down_open: u64, down_push: u64,
    left_in_bounds: u64, left_open: u64, left_push: u64,
    right_in_bounds: u64, right_open: u64, right_push: u64,
    col63_after_lt_push: u64,
    row63_after_up_push: u64,
    row63_and_col0: u64,
    max_queue_len: usize,
    queue_grows: u64,
}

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

fn bfs(mazes: &[u8], base: usize, dist: &mut Vec<i32>, queue: &mut Vec<usize>, st: &mut Stats) -> i32 {
    let mut i = 0;
    while i < CELLS {
        dist[i] = -1;
        i += 1;
    }
    queue.clear();
    let cap0 = queue.capacity();
    queue.push(0);
    if queue.capacity() != cap0 { st.queue_grows += 1; }
    dist[0] = 0;
    let goal = CELLS - 1;
    let mut head = 0;
    while head < queue.len() {
        let cur = queue[head];
        head += 1;
        st.popped += 1;
        let d = dist[cur];
        if cur == goal {
            st.goal_hits += 1;
            if queue.len() > st.max_queue_len { st.max_queue_len = queue.len(); }
            return d;
        }
        let y = cur / W;
        let x = cur % W;
        if y + 1 == H && x == 0 { st.row63_and_col0 += 1; }
        if y > 0 {
            st.up_in_bounds += 1;
            let n = cur - W;
            if mazes[base + n] == 0 {
                st.up_open += 1;
                if dist[n] < 0 {
                    st.up_push += 1;
                    if y + 1 == H { st.row63_after_up_push += 1; }
                    dist[n] = d + 1;
                    let c = queue.capacity();
                    queue.push(n);
                    if queue.capacity() != c { st.queue_grows += 1; }
                }
            }
        }
        if y + 1 < H {
            st.down_in_bounds += 1;
            let n = cur + W;
            if mazes[base + n] == 0 {
                st.down_open += 1;
                if dist[n] < 0 {
                    st.down_push += 1;
                    dist[n] = d + 1;
                    let c = queue.capacity();
                    queue.push(n);
                    if queue.capacity() != c { st.queue_grows += 1; }
                }
            }
        }
        if x > 0 {
            st.left_in_bounds += 1;
            let n = cur - 1;
            if mazes[base + n] == 0 {
                st.left_open += 1;
                if dist[n] < 0 {
                    st.left_push += 1;
                    if x + 1 == W { st.col63_after_lt_push += 1; }
                    dist[n] = d + 1;
                    let c = queue.capacity();
                    queue.push(n);
                    if queue.capacity() != c { st.queue_grows += 1; }
                }
            }
        }
        if x + 1 < W {
            st.right_in_bounds += 1;
            let n = cur + 1;
            if mazes[base + n] == 0 {
                st.right_open += 1;
                if dist[n] < 0 {
                    st.right_push += 1;
                    dist[n] = d + 1;
                    let c = queue.capacity();
                    queue.push(n);
                    if queue.capacity() != c { st.queue_grows += 1; }
                }
            }
        }
    }
    if queue.len() > st.max_queue_len { st.max_queue_len = queue.len(); }
    -1
}

fn main() {
    let mut rng = Lcg { state: 12345 };
    let mazes = make_mazes(&mut rng);
    let mut dist: Vec<i32> = vec![-1; CELLS];
    let mut queue: Vec<usize> = Vec::with_capacity(CELLS);
    let mut checksum: u64 = 0;
    let mut unreachable: u64 = 0;
    let mut st = Stats::default();
    let mut iter = 0;
    while iter < ITERS {
        let r = bfs(&mazes, (iter % MAZES) * CELLS, &mut dist, &mut queue, &mut st);
        if r < 0 { unreachable += 1; }
        checksum = (checksum * 31 + (r + 1) as u64) % MODULUS;
        iter += 1;
    }
    println!("checksum {} (runs {}, unreachable {})", checksum, ITERS, unreachable);
    println!("popped={} goal_hits={} non_goal={}", st.popped, st.goal_hits, st.popped - st.goal_hits);
    println!("up:    in_bounds={} open={} push={}", st.up_in_bounds, st.up_open, st.up_push);
    println!("down:  in_bounds={} open={} push={}", st.down_in_bounds, st.down_open, st.down_push);
    println!("left:  in_bounds={} open={} push={}", st.left_in_bounds, st.left_open, st.left_push);
    println!("right: in_bounds={} open={} push={}", st.right_in_bounds, st.right_open, st.right_push);
    let total_checks = st.up_in_bounds + st.down_in_bounds + st.left_in_bounds + st.right_in_bounds;
    let total_open = st.up_open + st.down_open + st.left_open + st.right_open;
    let total_push = st.up_push + st.down_push + st.left_push + st.right_push;
    println!("total: neighbor_checks={} open={} pushes={} max_queue_len={} queue_grows={}", total_checks, total_open, total_push, st.max_queue_len, st.queue_grows);
    println!("edges: col63_after_lt_push={} row63_after_up_push={} row63_and_col0={}", st.col63_after_lt_push, st.row63_after_up_push, st.row63_and_col0);
}
