package routing

// Planner computes van routes. Routes are recomputed nightly and on demand; the solver is OR-Tools via cgo.
type Planner struct{}
