"""Pool configurations as data.  A configuration file is JSON with optional keys:

 "D": 2e7, "common": {minisim keys shared by all},
 "curves": [{"name": "cp", "curve": {...}}, ...],     (grid)
 "fees_bp": [...], "lp_profit_fraction": [...], "boost_rate": [...],     (grid, flat_fee)
 "explicit": [{"name": ..., <minisim configuration keys, any fee model>}, ...]   (real pools)

expand() returns a list of dicts: {"cid", "name", "curve_name", "A", "fee_bp", "lpf", "boost", "minisim": {...}}.
"""
from __future__ import annotations
import json, copy

COMMON_DEFAULT = {"adjustment_step": 0.006, "ma_half_time": 600, "gas_fee": 0, "n": 2, "log": 0,
                  "allowed_extra_profit": 1e-10, "ext_fee": 0.0}


def _cid(curve_name, fee_bp, lpf, boost):
    return f"{curve_name}|f{fee_bp:g}|lpf{lpf:g}|b{boost:g}"


def expand(spec):
    if isinstance(spec, str):
        spec = json.load(open(spec))
    D = float(spec.get("D", 2e7))
    common = dict(COMMON_DEFAULT)
    common.update(spec.get("common", {}))
    out = []
    for c in spec.get("curves", []):
        for f in spec.get("fees_bp", []):
            for lpf in spec.get("lp_profit_fraction", [0.45]):
                for b in spec.get("boost_rate", [0.0]):
                    m = copy.deepcopy(common)
                    m["curve"] = copy.deepcopy(c["curve"])
                    m["fee"] = {"type": "flat_fee", "fee": f / 1e4, "boost_rate": b}
                    m["D"] = D
                    m["lp_profit_fraction"] = lpf
                    out.append({"cid": _cid(c["name"], f, lpf, b), "name": c["name"], "curve_name": c["name"],
                                "A": c["curve"].get("A", float("nan")), "fee_bp": float(f), "lpf": float(lpf),
                                "boost": float(b), "minisim": m})
    for e in spec.get("explicit", []):
        e = copy.deepcopy(e)
        name = e.pop("name")
        m = copy.deepcopy(common)
        m["D"] = D
        m.update(e)
        fee = m["fee"]
        fb = fee.get("fee", float("nan")) * 1e4 if fee.get("type") == "flat_fee" else float("nan")
        out.append({"cid": name, "name": name, "curve_name": m["curve"]["type"], "A": m["curve"].get("A", float("nan")),
                    "fee_bp": fb, "lpf": float(m.get("lp_profit_fraction", 0.5)),
                    "boost": float(fee.get("boost_rate", 0.0)), "minisim": m})
    ids = [o["cid"] for o in out]
    assert len(ids) == len(set(ids)), "duplicate configuration ids"
    return out
