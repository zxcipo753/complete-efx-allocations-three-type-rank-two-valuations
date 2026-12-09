// Exact cell, fairness, and dominance certificates on small labeled allocations.
#include <algorithm>
#include <array>
#include <cassert>
#include <iostream>
#include <numeric>
#include <set>
#include <vector>

using std::vector;
using Row = vector<int>;
using Matrix = vector<Row>;
struct Point {
    Row bundles, u;
    int fair;
};

vector<Point> enumerate(const Matrix &v, bool charity = false) {
    int n = v.size(), m = v[0].size(), limit = 1 << m;
    Matrix sums(n, Row(limit)), trim(n, Row(limit));
    for (int i = 0; i < n; ++i)
        for (int b = 1; b < limit; ++b) {
            sums[i][b] = sums[i][b & (b - 1)] + v[i][__builtin_ctz(b)];
            for (int z = b; z; z &= z - 1)
                trim[i][b] = std::max(trim[i][b], sums[i][b ^ (z & -z)]);
        }
    vector<Point> out;
    Row x(n);
    auto visit = [&](auto &&self, int j) -> void {
        if (j == m) {
            Row u(n);
            int fair = 0;
            for (int i = 0; i < n; ++i) {
                u[i] = sums[i][x[i]];
                if (std::all_of(x.begin(), x.end(), [&](int b) { return trim[i][b] <= u[i]; }))
                    fair |= 1 << i;
            }
            out.push_back({x, u, fair});
            return;
        }
        for (int i = 0; i < n; ++i) {
            x[i] |= 1 << j;
            self(self, j + 1);
            x[i] ^= 1 << j;
        }
        if (charity)
            self(self, j + 1);
    };
    visit(visit, 0);
    return out;
}

bool dominates(const Row &u, const Row &v) {
    if (u == v)
        return false;
    for (size_t i = 0; i < u.size(); ++i)
        if (u[i] < v[i])
            return false;
    return true;
}
bool efficient(const Point &p, const vector<Point> &all) {
    return std::none_of(all.begin(), all.end(),
                        [&](const Point &q) { return dominates(q.u, p.u); });
}
void same_goods(const Matrix &v, const Row &x, const Row &better) {
    auto complete = enumerate(v);
    auto it = std::find_if(complete.begin(), complete.end(),
                           [&](const Point &p) { return p.bundles == x; });
    int everyone = (1 << v.size()) - 1;
    assert(it != complete.end() && it->fair == everyone && !efficient(*it, complete));
    assert(std::any_of(complete.begin(), complete.end(), [&](const Point &p) {
        return p.bundles == better && dominates(p.u, it->u);
    }));
    for (const auto &p : enumerate(v, true))
        assert(!dominates(p.u, it->u) || p.fair != everyone);
}

void leximin(const Matrix &v, const Row &c, const vector<Row> &winners, const Row &satisfied) {
    const auto all = enumerate(v);
    int covered = 0;
    for (int i = 0; i < 3; ++i) {
        // After reducing weight i infinitesimally, these are exactly the eligible
        // maximizers of the first coordinate. The remaining ratios decide their order.
        int scale = c[0] * c[1] * c[2];
        Row best;
        vector<Point> selected;
        for (const auto &p : all) {
            if (!efficient(p, all))
                continue;
            bool active = true;
            for (int j = 0; j < 3; ++j)
                if (p.u[j] < c[j])
                    active = false;
            if (!active)
                continue;
            assert(p.fair != 7);
            int tight = 0;
            for (int j = 0; j < 3; ++j)
                if (p.u[j] == c[j])
                    tight |= 1 << j;
            assert(tight);
            if (tight != (1 << i))
                continue;
            Row ratios;
            for (int j = 0; j < 3; ++j)
                if (i != j)
                    ratios.push_back(p.u[j] * (scale / c[j]));
            std::sort(ratios.begin(), ratios.end());
            if (ratios > best) {
                best = ratios;
                selected.clear();
            }
            if (ratios == best)
                selected.push_back(p);
        }
        assert(selected.size() == 1 && selected[0].bundles == winners[i] &&
               selected[0].fair == satisfied[i]);
        covered |= selected[0].fair;
    }
    assert(covered == 7);
}

void product_corner() {
    Matrix v = {{7, 8, 5, 1, 1}, {6, 7, 4, 6, 2}, {4, 7, 2, 3, 6}};
    auto all = enumerate(v);
    vector<Point> winners;
    for (const auto &p : all) {
        int prod = p.u[0] * p.u[1] * p.u[2];
        assert(prod <= 936);
        if (prod == 936) {
            assert(p.fair != 7 && efficient(p, all));
            winners.push_back(p);
        }
    }
    assert(winners.size() == 3);
    const vector<Row> labels = {{6, 9, 16}, {5, 10, 16}, {5, 8, 18}};
    const Row satisfied = {3, 3, 5};
    int covered = 0;
    for (int i = 0; i < 3; ++i) {
        int best = 0;
        for (const auto &p : winners)
            best = std::max(best, p.u[i]);
        int chosen = 0;
        for (const auto &p : winners)
            if (p.u[i] == best) {
                assert(p.bundles == labels[i] && p.fair == satisfied[i]);
                ++chosen;
                covered |= p.fair;
            }
        assert(chosen == 1);
    }
    assert(covered == 7);
}

void two_agent_frontiers() {
    for (int code = 0; code < 729; ++code) {
        Matrix v(2, Row(3));
        int digits = code;
        for (auto &row : v)
            for (int &value : row) {
                value = 1 + digits % 3;
                digits /= 3;
            }
        const auto all = enumerate(v);
        vector<Point> frontier;
        std::set<int> first_values;
        for (const auto &p : all)
            if (efficient(p, all)) {
                frontier.push_back(p);
                first_values.insert(p.u[0]);
            }
        assert(std::any_of(frontier.begin(), frontier.end(),
                           [](const Point &p) { return p.fair == 3; }));
        const int second_total = std::accumulate(v[1].begin(), v[1].end(), 0);
        for (const auto &p : frontier)
            if (!(p.fair & 1)) {
                auto next = first_values.upper_bound(p.u[0]);
                assert(next != first_values.end());
                for (const auto &q : frontier)
                    if (q.u[0] == *next)
                        assert(2 * q.u[1] >= second_total);
            }
    }
}

void wall() {
    std::array<std::set<Row>, 3> fair;
    std::array<Row, 3> order;
    for (int d = -1; d <= 1; ++d) {
        Matrix v = {{216, 102, 318 + d, 69}, {53, 65, 70, 67}};
        for (int i = 0; i < 2; ++i)
            for (int x = 0; x < 16; ++x)
                for (int y = 0; y < x; ++y) {
                    if (x & y)
                        continue;
                    int a = 0, b = 0;
                    for (int k = 0; k < 4; ++k) {
                        if (x & (1 << k))
                            a += v[i][k];
                        if (y & (1 << k))
                            b += v[i][k];
                    }
                    int sign = (a > b) - (a < b);
                    order[d + 1].push_back(sign);
                    assert(sign != 0 || (i == 0 && x == 4 && y == 3 && d == 0));
                }
        for (const auto &p : enumerate(v))
            if (p.fair == 3)
                fair[d + 1].insert(p.bundles);
    }
    int flips = 0;
    for (size_t i = 0; i < order[0].size(); ++i)
        flips += order[0][i] != order[2][i];
    assert(flips == 1 && fair[0].size() == 4 && fair[1].size() == 5 && fair[2].size() == 4);
    auto joined = fair[0];
    joined.insert(fair[2].begin(), fair[2].end());
    assert(joined == fair[1] && fair[0].count({3, 12}) && !fair[2].count({3, 12}));
    assert(fair[2].count({4, 11}) && !fair[0].count({4, 11}));
}

int main() {
    leximin({{4, 35, 18, 7, 28}, {45, 24, 34, 2, 12}, {47, 21, 16, 25, 34}}, {7, 36, 80},
            {{8, 6, 17}, {2, 12, 17}, {4, 1, 26}}, {6, 5, 6});
    leximin({{41, 32, 1, 33, 33, 36}, {30, 35, 44, 13, 47, 45}, {36, 9, 31, 16, 42, 8}},
            {109, 44, 42}, {{35, 16, 12}, {41, 4, 18}, {41, 6, 16}}, {5, 1, 3});
    product_corner();
    two_agent_frontiers();
    wall();
    same_goods({{4, 2, 0, 3, 38}, {0, 3, 13, 4, 33}}, {15, 16}, {11, 20});
    Row a = {28, 33, 40, 21, 3, 0}, b = {0, 25, 0, 21, 12, 22}, mid;
    for (size_t j = 0; j < a.size(); ++j)
        mid.push_back(17 * a[j] + 83 * b[j]);
    same_goods({a, mid, b}, {4, 49, 10}, {4, 25, 34});
    const auto boundary = enumerate({{2, 1, 0}, {2, 0, 1}});
    int fair_count = 0, efficient_count = 0;
    for (const auto &p : boundary) {
        bool maximal = efficient(p, boundary);
        fair_count += p.fair == 3;
        efficient_count += maximal;
        assert(!maximal || p.fair != 3);
    }
    assert(fair_count == 2 && efficient_count == 2);
    // A good positive for one agent can be added with no strict Pareto improvement.
    for (const auto &p : enumerate({{2, 1}, {1, 0}}, true))
        assert(p.fair != 3 || !dominates(p.u, {2, 0}));
    std::cout << "{\"generic_walls\":1,\"two_agent_frontiers\":729,\"leximin_corners\":2,\"product_"
                 "corners\":1,"
                 "\"same_goods_partial_allocations\":[243,4096],\"zero_value_boundaries\":2}\n";
}
