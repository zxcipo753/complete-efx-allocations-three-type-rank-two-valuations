// Construct allocations by the proof's rules. Bit masks bound only the sizes of these tests.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <numeric>
#include <queue>
#include <random>
#include <vector>

using std::vector;
using Mask = unsigned;
using Allocation = vector<Mask>;
using Values = vector<long long>;
using Graph = vector<vector<int>>;
int first(Mask mask) {
    assert(mask);
    return __builtin_ctz(mask);
}
Mask bit(int i) { return Mask{1} << i; }
int size(Mask mask) { return __builtin_popcount(mask); }

struct Instance {
    vector<int> position;
    vector<Values> value;
    int n, m;
    Instance(vector<int> p, const vector<int> &a, const vector<int> &b)
        : position(p), n(static_cast<int>(p.size())), m(static_cast<int>(a.size())) {
        assert(m < 31 && n < 31 && a.size() == b.size());
        for (int x : p) {
            Values row;
            for (int g = 0; g < m; ++g)
                row.push_back((1000LL - x) * a[g] + 1LL * x * b[g]);
            value.push_back(row);
        }
    }
    long long sum(int i, Mask b) const {
        long long total = 0;
        for (; b; b &= b - 1)
            total += value[i][first(b)];
        return total;
    }
    Values own(const Allocation &x) const {
        Values u(n);
        for (int i = 0; i < n; ++i)
            u[i] = sum(i, x[i]);
        return u;
    }
    bool fair(const Allocation &x) const {
        Values u = own(x);
        for (int i = 0; i < n; ++i)
            for (Mask b : x) {
                long long total = sum(i, b);
                for (Mask h = b; h; h &= h - 1)
                    if (total - value[i][first(h)] > u[i])
                        return false;
            }
        return true;
    }
};

Mask occupied(const Allocation &x) {
    Mask all = 0;
    for (Mask b : x) {
        assert(!(all & b));
        all |= b;
    }
    return all;
}

struct Minimal {
    Mask goods, champions;
};

Minimal shrink(const Instance &v, const Values &u, Mask pool, std::mt19937 &rng) {
    Values totals(v.n);
    vector<int> order;
    for (Mask h = pool; h; h &= h - 1)
        order.push_back(first(h));
    for (size_t j = order.size(); j > 1; --j)
        std::swap(order[j - 1], order[rng() % j]);
    for (int i = 0; i < v.n; ++i)
        totals[i] = v.sum(i, pool);
    bool envied = false;
    for (int i = 0; i < v.n; ++i)
        if (totals[i] > u[i])
            envied = true;
    if (!envied)
        return {0, 0};
    for (int h : order) {
        bool removable = false;
        for (int i = 0; i < v.n; ++i)
            if (totals[i] - v.value[i][h] > u[i]) {
                removable = true;
                break;
            }
        if (removable) {
            pool ^= bit(h);
            for (int i = 0; i < v.n; ++i)
                totals[i] -= v.value[i][h];
        }
    }
    Mask ch = 0;
    for (int i = 0; i < v.n; ++i)
        if (totals[i] > u[i])
            ch |= bit(i);
    assert(ch);
    // Check the deletion certificate independently of the greedy decision.
    for (Mask h = pool; h; h &= h - 1)
        for (int i = 0; i < v.n; ++i)
            assert(totals[i] - v.value[i][first(h)] <= u[i]);
    return {pool, ch};
}

struct Envy {
    Graph edges;
    vector<int> degree, cycle;
    Envy(const Instance &v, const Allocation &x, const Values &u) : edges(v.n), degree(v.n) {
        for (int i = 0; i < v.n; ++i)
            for (int j = 0; j < v.n; ++j)
                if (v.sum(i, x[j]) > u[i]) {
                    edges[i].push_back(j);
                    ++degree[j];
                }
        vector<int> color(v.n), stack;
        auto visit = [&](auto &&self, int i) -> bool {
            color[i] = 1;
            stack.push_back(i);
            for (int j : edges[i]) {
                if (color[j] == 1) {
                    cycle.assign(std::find(stack.begin(), stack.end(), j), stack.end());
                    return true;
                }
                if (color[j] == 0 && self(self, j))
                    return true;
            }
            stack.pop_back();
            color[i] = 2;
            return false;
        };
        for (int i = 0; i < v.n && cycle.empty(); ++i)
            if (!color[i])
                visit(visit, i);
    }
    vector<int> parents(int s, Mask allowed) const {
        vector<int> par(edges.size(), -1);
        assert(allowed & bit(s));
        std::queue<int> q;
        par[s] = s;
        q.push(s);
        while (!q.empty()) {
            int i = q.front();
            q.pop();
            for (int j : edges[i])
                if (par[j] < 0 && (allowed & bit(j))) {
                    par[j] = i;
                    q.push(j);
                }
        }
        return par;
    }
};

struct Source {
    int rep;
    Mask members, reach;
    Minimal z{};
    Mask core = 0, rest = 0;
};

enum Rule {
    cycle,
    free_good,
    local,
    two_types,
    outer_pair,
    neighboring_pair,
    three_cycle,
    outside_scope
};
struct Counts {
    std::array<int, 8> rule{};
    int tested = 0, duplicates = 0, exterior = 0;
};

Rule augment(const Instance &v, Allocation &x, Mask g, std::mt19937 &rng, Counts &count) {
    const Allocation old = x;
    Values u = v.own(x);
    Envy graph(v, x, u);
    if (!graph.cycle.empty()) {
        auto &c = graph.cycle;
        for (size_t j = 0; j < c.size(); ++j)
            x[c[j]] = old[c[(j + 1) % c.size()]];
        return cycle;
    }
    std::map<int, Mask> groups;
    for (int i = 0; i < v.n; ++i)
        if (!graph.degree[i])
            groups[v.position[i]] |= bit(i);
    if (groups.size() > 3)
        return outside_scope;
    Mask all = bit(v.n) - 1;
    vector<Source> sources;
    for (auto [pos, members] : groups) {
        int rep = first(members);
        Mask reach = members;
        auto par = graph.parents(rep, all);
        for (int i = 0; i < v.n; ++i)
            if (par[i] >= 0)
                reach |= bit(i);
        sources.push_back({rep, members, reach});
        (void)pos;
    }
    Mask used = 0;
    auto route = [&](const Source &s, Minimal e, Mask allowed) {
        Mask targets = e.champions & s.reach & allowed;
        assert(targets);
        int q = first(targets);
        if (s.members & bit(q))
            q = s.rep;
        assert(e.champions & bit(q));
        auto par = graph.parents(s.rep, allowed);
        assert(par[q] >= 0);
        x[q] = e.goods;
        for (;;) {
            assert(!(used & bit(q)));
            used |= bit(q);
            if (q == s.rep)
                break;
            x[par[q]] = old[q];
            q = par[q];
        }
    };
    auto singleton = shrink(v, u, g, rng);
    if (singleton.champions) {
        for (const auto &s : sources)
            if (s.reach & singleton.champions) {
                route(s, singleton, all);
                return local;
            }
        assert(false);
    }
    for (auto &s : sources) {
        s.z = shrink(v, u, x[s.rep] | g, rng);
        if (!s.z.champions) {
            x[s.rep] |= g;
            return free_good;
        }
        if (s.z.champions & s.reach) {
            route(s, s.z, all);
            return local;
        }
        assert(s.z.goods & g);
        s.core = s.z.goods ^ g;
        s.rest = x[s.rep] ^ s.core;
        assert(s.core);
    }
    int T = static_cast<int>(sources.size());
    assert(T >= 2);
    if (std::any_of(sources.begin(), sources.end(),
                    [](const Source &s) { return size(s.members) > 1; }))
        ++count.duplicates;
    if (std::any_of(v.position.begin(), v.position.end(),
                    [&](int p) { return p < groups.begin()->first || p > groups.rbegin()->first; }))
        ++count.exterior;
    auto arrow = [&](int i, int j) { return (sources[i].z.champions & sources[j].reach) != 0; };
    auto mutual = [&](int i, int j) { return arrow(i, j) && arrow(j, i); };
    if (T == 2 || (!mutual(0, 2) && (mutual(0, 1) || mutual(1, 2)))) {
        int i = (T == 2 || mutual(0, 1)) ? 0 : 2;
        int j = 1;
        const auto &s = sources[i];
        const auto &t = sources[j];
        auto e = shrink(v, u, t.core | s.rest, rng);
        route(s, e, s.reach);
        route(t, s.z, all ^ s.reach);
        return T == 2 ? two_types : neighboring_pair;
    }
    const auto &left = sources.front();
    const auto &right = sources.back();
    Mask low = 0, high = 0;
    for (int i = 0; i < v.n; ++i) {
        if (v.position[i] <= groups.begin()->first)
            low |= bit(i);
        if (v.position[i] >= groups.rbegin()->first)
            high |= bit(i);
    }
    route(left, shrink(v, u, right.core | left.rest, rng), low);
    route(right, shrink(v, u, left.core | right.rest, rng), high);
    return mutual(0, 2) ? outer_pair : three_cycle;
}

Rule checked(const Instance &v, Allocation &x, Mask g, std::mt19937 &rng, Counts &counts) {
    assert(v.fair(x));
    Mask before = occupied(x);
    assert(!(before & g) && size(g) == 1);
    Values u = v.own(x);
    Rule rule = augment(v, x, g, rng, counts);
    ++counts.rule[rule];
    if (rule == outside_scope)
        return rule;
    ++counts.tested;
    Mask after = occupied(x);
    assert(!(after & ~(before | g)) && v.fair(x));
    Values y = v.own(x);
    for (int i = 0; i < v.n; ++i)
        assert(y[i] >= u[i]);
    assert(y != u || (rule == free_good && after == (before | g)));
    return rule;
}

void targeted(std::mt19937 &rng, Counts &counts) {
    vector<Instance> data = {
        {{0, 500, 1000},
         {22, 45, 53, 76, 66, 38, 130, 82, 101},
         {26, 0, 70, 85, 15, 79, 1, 117, 76}},
        {{0, 500, 1000},
         {29, 45, 53, 65, 66, 51, 130, 82, 95},
         {12, 0, 64, 85, 15, 79, 0, 114, 76}},
        {{0, 500, 1000},
         {29, 45, 53, 61, 66, 51, 130, 82, 94},
         {12, 0, 64, 85, 15, 79, 9, 114, 76}},
        {{0, 500, 1000}, {124, 45, 2, 82, 94, 6, 133, 58, 78}, {46, 34, 72, 14, 3, 27, 1, 0, 56}},
        {{200, 200, 500, 500, 800, 800},
         {52, 68, 52, 68, 0, 80, 0, 80, 80, 0, 80, 0, 60},
         {79, 0, 79, 0, 107, 12, 107, 12, 27, 92, 27, 92, 32}},
        {{0, 200, 500, 800, 1000},
         {141, 52, 68, 0, 80, 80, 0, 0, 60},
         {0, 79, 0, 107, 12, 27, 92, 140, 32}}};
    vector<Allocation> allocations = {
        {72, 146, 37},      {72, 146, 37}, {72, 146, 37}, {9, 178, 68}, {3, 12, 48, 192, 768, 3072},
        {1, 6, 24, 96, 128}};
    for (size_t k = 0; k < data.size(); ++k)
        for (int trial = 0; trial < 160; ++trial) {
            Allocation x = allocations[k];
            checked(data[k], x, bit(data[k].m - 1), rng, counts);
        }
    for (Rule r : {two_types, outer_pair, neighboring_pair, three_cycle})
        assert(counts.rule[r] > 0);
    assert(counts.duplicates && counts.exterior);
}

int main() {
    std::mt19937 rng(20261209);
    int completed = 0;
    Counts construction, general, targets;
    std::array<int, 11> completed_by_size{};
    for (auto [n, m, trials] : vector<std::array<int, 3>>{{3, 8, 2000},
                                                          {3, 12, 1750},
                                                          {4, 10, 2000},
                                                          {4, 15, 1750},
                                                          {5, 14, 1750},
                                                          {6, 18, 1000},
                                                          {7, 20, 500},
                                                          {8, 22, 1000},
                                                          {9, 24, 250},
                                                          {10, 25, 500}}) {
        for (int t = 0; t < trials; ++t) {
            int mid = 1 + static_cast<int>(rng() % 999);
            vector<int> p = {0, mid, 1000}, a(m), b(m);
            for (int i = 3; i < n; ++i)
                p.push_back(p[rng() % 3]);
            std::sort(p.begin(), p.end());
            for (int j = 0; j < m; ++j)
                for (int *z : {&a[j], &b[j]}) {
                    switch (t % 5) {
                    case 0:
                        *z = rng() % 101;
                        break;
                    case 1:
                        *z = rng() % 3 == 0 ? 0 : 1 + rng() % 50;
                        break;
                    case 2:
                        *z = 1 << (rng() % 11);
                        break;
                    case 3:
                        *z = rng() % 6;
                        break;
                    default:
                        *z = (rng() % 3 == 0 ? 80 : 0) + rng() % 16;
                    }
                }
            Instance v(p, a, b);
            Allocation x(n);
            Mask missing = bit(m) - 1;
            while (missing) {
                checked(v, x, bit(first(missing)), rng, construction);
                missing = (bit(m) - 1) ^ occupied(x);
            }
            assert(v.fair(x));
            ++completed_by_size[n];
            ++completed;
        }
    }
    assert(completed == 12500);
    for (int n : {4, 5, 6, 7, 8})
        for (int t = 0; t < 2400; ++t) {
            vector<int> p(n), a(n + 1), b(n + 1);
            std::iota(p.begin(), p.end(), 0);
            for (int &z : p)
                z = 1000 * z / (n - 1);
            for (int &x : a)
                x = rng() % 60;
            for (int &x : b)
                x = rng() % 60;
            Instance v(p, a, b);
            Allocation x(n);
            for (int i = 0; i < n; ++i)
                x[i] = bit(i);
            // Expose acyclic general-rank-two states before checking the source-count premise.
            for (;;) {
                auto old = x;
                Envy envy(v, x, v.own(x));
                if (envy.cycle.empty())
                    break;
                const auto &c = envy.cycle;
                for (size_t j = 0; j < c.size(); ++j)
                    x[c[j]] = old[c[(j + 1) % c.size()]];
            }
            checked(v, x, bit(n), rng, general);
        }
    assert(general.tested > 0 && general.rule[cycle] == 0);
    targeted(rng, targets);
    std::cout << "{\"complete_by_agents\":{";
    for (int n = 3; n <= 10; ++n)
        std::cout << (n == 3 ? "" : ",") << "\"" << n << "\":" << completed_by_size[n];
    std::cout << "},\"complete_instances\":" << completed
              << ",\"construction_steps\":" << construction.tested
              << ",\"general_steps\":" << general.tested
              << ",\"out_of_scope\":" << general.rule[outside_scope]
              << ",\"targeted_steps\":" << targets.tested
              << ",\"targeted_two_types\":" << targets.rule[two_types]
              << ",\"targeted_outer_pair\":" << targets.rule[outer_pair]
              << ",\"targeted_neighboring_pair\":" << targets.rule[neighboring_pair]
              << ",\"targeted_three_cycle\":" << targets.rule[three_cycle]
              << ",\"targeted_duplicate_sources\":" << targets.duplicates
              << ",\"targeted_exterior_agents\":" << targets.exterior << "}\n";
}
