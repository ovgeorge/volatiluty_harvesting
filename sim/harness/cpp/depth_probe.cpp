// T0 depth probe: links against the UNMODIFIED upstream libminisim.a and calls its Curve classes.
// For each curve and z = ln(p/s) it finds the state on the invariant curve whose (scaled) marginal price is e^z,
// then measures local depth c(z) = (dx0 / d ln q) / (V/4), the same quantity for xy=k with the same value V (= V/4 per unit ln q).
//   x0: coin0 balance, q: marginal price of coin1 in coin0 (price_scale = 1), V = x0 + x1 q.
// Output CSV: curve,A,z,c,V_over_D,x0_share,price_check
#include "simulation.hpp"
#include <cstdio>
#include <memory>
#include <cmath>
#include <vector>
#include <string>

struct Sample { money x0, x1, q; bool ok; };

static Sample state_at(const Curve& c, money D, money z) {
    Prices pr = {1.L, 1.L};
    AMMState st(D, pr);                  // balanced: x0 = x1 = D/2
    TokensXP xp(st);
    try {
        c.computeXforP(st, expl(z), xp);
    } catch (...) { return {0, 0, 0, false}; }
    AMMState s2(Tokens{{xp[0], xp[1]}}, pr);
    return {xp[0], xp[1], c.computeP(s2), true};
}

int main(int argc, char** argv) {
    const money D = 2e7L;
    const money h = 1e-5L;
    std::vector<std::pair<std::string, double>> curves = {{"cp", 0}, {"stableswap", 2}, {"stableswap", 5}, {"stableswap", 10}, {"stableswap", 20}};
    printf("curve,A,z,c,V_over_D,x0_share,price_check\n");
    for (auto& [name, A] : curves) {
        std::unique_ptr<Curve> c;
        if (name == "cp") c = std::make_unique<ConstantProduct>();
        else c = std::make_unique<Stableswap>((money)A);
        for (int k = -150; k <= 150; k++) {
            money z = k * 0.01L;
            Sample lo = state_at(*c, D, z - h), mid = state_at(*c, D, z), hi = state_at(*c, D, z + h);
            if (!lo.ok || !mid.ok || !hi.ok) continue;
            money dx0 = (hi.x0 - lo.x0) / (2 * h);   // per unit ln q (q = e^z at scale 1)
            money V   = mid.x0 + mid.x1 * mid.q;
            money cc  = dx0 / (V / 4);
            printf("%s,%g,%.2Lf,%.10Lf,%.10Lf,%.8Lf,%.3Le\n", name.c_str(), A, z, cc, V / D, mid.x0 / V, (mid.q - expl(z)) / expl(z));
        }
    }
    return 0;
}
