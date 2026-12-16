#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

extern "C" int search_grid(int rows, int columns, int count, int layer_mask,
                           const uint8_t *blocked, const uint8_t *vias,
                           const uint8_t *starts, const uint8_t *targets,
                           const float *soft, float via_cost, int *path,
                           int *reach) {
    const int area = rows * columns, total = area * count;
    int lo_row = rows, hi_row = 0, lo_col = columns, hi_col = 0;
    for (int idx = 0; idx < total; ++idx) {
        if (!targets[idx]) continue;
        const int row = idx % area / columns, col = idx % columns;
        lo_row = std::min(lo_row, row);
        lo_col = std::min(lo_col, col);
        hi_row = std::max(hi_row, row);
        hi_col = std::max(hi_col, col);
    }
    auto estimate = [&](int idx) {
        const int row = idx % area / columns, col = idx % columns;
        const int dr = std::max({lo_row - row, row - hi_row, 0});
        const int dc = std::max({lo_col - col, col - hi_col, 0});
        return float(std::max(dr, dc)) + .41421356f * float(std::min(dr, dc));
    };
    using Entry = std::pair<float, int>;
    std::priority_queue<Entry, std::vector<Entry>, std::greater<Entry>> queue;
    std::vector<float> costs(total, std::numeric_limits<float>::infinity());
    std::vector<int> parents(total, -1);
    for (int idx = 0; idx < total; ++idx) {
        if (!starts[idx]) continue;
        costs[idx] = 0;
        queue.emplace(estimate(idx), idx);
    }
    while (!queue.empty()) {
        const auto [priority, idx] = queue.top();
        queue.pop();
        if (priority > costs[idx] + estimate(idx) + 0.001f) continue;
        if (targets[idx]) {
            int length = 0;
            for (int node = idx; node >= 0; node = parents[node]) path[length++] = node;
            std::reverse(path, path + length);
            return length;
        }
        const int position = idx % area, layer = idx / area;
        int *info = reach + 6 * layer;
        const int row = position / columns, col = position % columns;
        if (info[0]++ == 0) {
            info[1] = info[3] = col;
            info[2] = info[4] = row;
        }
        info[1] = std::min(info[1], col);
        info[2] = std::min(info[2], row);
        info[3] = std::max(info[3], col);
        info[4] = std::max(info[4], row);
        info[5] += bool(vias[position]);
        auto push = [&](int next, float distance) {
            const float candidate = costs[idx] + distance;
            if (candidate >= costs[next]) return;
            costs[next] = candidate;
            parents[next] = idx;
            queue.emplace(candidate + estimate(next), next);
        };
        for (int dy = -1; dy <= 1; ++dy) {
            if (row + dy < 0 || row + dy >= rows) continue;
            for (int dx = -1; dx <= 1; ++dx) {
                if ((!dx && !dy) || col + dx < 0 || col + dx >= columns) continue;
                const int next = idx + dy * columns + dx;
                if (blocked[next] || (dx && dy && (blocked[idx + dx] || blocked[idx + dy * columns]))) continue;
                push(next, (dx && dy ? 1.41421356f : 1.0f) * soft[next]);
            }
        }
        if (vias[position]) {
            for (int next = 0; next < count; ++next) {
                if (next == layer || !(layer_mask & (1 << next)) || blocked[next * area + position]) continue;
                push(next * area + position, via_cost);
            }
        }
    }
    return 0;
}
