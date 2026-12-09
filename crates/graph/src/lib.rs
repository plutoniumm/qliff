//! Coupling-map graphs: a circuit's two-qubit graph on a chip (`embed`) and qubit distances (`hops`), on petgraph.
use petgraph::algo::{dijkstra, isomorphism::subgraph_isomorphisms_iter};
use petgraph::graph::{NodeIndex, UnGraph};


fn graph(n: usize, edges: &[[u32; 2]]) -> UnGraph<(), ()> {
    let mut g = UnGraph::with_capacity(n, edges.len());
    for _ in 0..n {
        g.add_node(());
    }
    for &[a, b] in edges {
        if a != b && g.find_edge(NodeIndex::new(a as usize), NodeIndex::new(b as usize)).is_none() {
            g.add_edge(NodeIndex::new(a as usize), NodeIndex::new(b as usize), ());
        }
    }
    g
}

/// Up to `most` placements of the small graph on the big one: per placement, the big node each small node sits on.
// VF2 matches induced subgraphs only, so an extra big edge refuses a seat; the caller falls back to monomorphisms.
pub fn embed(n: usize, small: &[[u32; 2]], m: usize, big: &[[u32; 2]], most: usize) -> Vec<Vec<u32>> {
    let (g0, g1) = (graph(n, small), graph(m, big));
    let (r0, r1) = (&g0, &g1);
    let (mut nm, mut em) = (|_: &(), _: &()| true, |_: &(), _: &()| true);
    let found: Vec<Vec<u32>> = match subgraph_isomorphisms_iter(&r0, &r1, &mut nm, &mut em) {
        None => vec![],
        Some(it) => it.take(most).map(|f| f.into_iter().map(|x| x as u32).collect()).collect(),
    };
    found
}

/// Per qubit of `from`, the shortest path (in couplers) from it to every node, u32::MAX where none.
pub fn hops(m: usize, edges: &[[u32; 2]], from: &[u32]) -> Vec<u32> {
    let g = graph(m, edges);
    let mut out = vec![u32::MAX; from.len() * m];
    for (i, &s) in from.iter().enumerate() {
        for (v, d) in dijkstra(&g, NodeIndex::new(s as usize), None, |_| 1u32) {
            out[i * m + v.index()] = d;
        }
    }
    out
}

#[cfg(feature = "py")]
pub mod py;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn path_on_ring() {
        let ring: Vec<[u32; 2]> = (0..6).map(|i| [i, (i + 1) % 6]).collect();
        let found = embed(3, &[[0, 1], [1, 2]], 6, &ring, 100);
        assert_eq!(found.len(), 12);
        for f in &found {
            assert!(hops(6, &ring, &[f[0]])[f[1] as usize] == 1 && hops(6, &ring, &[f[1]])[f[2] as usize] == 1);
        }
        assert!(embed(3, &[[0, 1], [1, 2], [2, 0]], 6, &ring, 1).is_empty());
        assert_eq!(hops(6, &ring, &[0, 3]), vec![0, 1, 2, 3, 2, 1, 3, 2, 1, 0, 1, 2]);
    }
}
