"""Small archive-node read (the only chain read of this project): the three May26 BTC fee-policy contracts at head.

  * eth_call config() / is_killed() / AGGREGATOR() / POOL() at block 26,576,636,
  * eth_getLogs (all topics) of the three policy addresses over 26,465,000..26,576,636 (10,000-block ranges).
Replies are stored as served, once, under ~/datasets/ethereum/mainnet/<kind>/minisim_gain_attribution_20261210/ and registered in
~/datasets/ethereum/_manifest.csv. Refuses to overwrite. The endpoint is read from the user's global instructions' public
load-balancer address and is not stored in the output.
"""
import json, gzip, os, csv, fcntl, hashlib, urllib.request, sys, uuid
from pathlib import Path
from Crypto.Hash import keccak

DS = Path(os.environ.get('VH_DATASETS', '/home/george/datasets')) / 'ethereum'
JOB = 'minisim_gain_attribution_20261210'
NOTE = 'minisim-gain-attribution (onchain side), 2026-12-10; '
POLICIES = {'wbtc_v3': '0x8c8cd70277b02e24aa9afe3dbad1ee10443eff2d', 'cbbtc_v3': '0xe28a23c5bfd057dd0ed398fa6bb9d33abb41c044',
            'tbtc_v3': '0x4eacfb0b18302d8203ed1e203ba2fd9d5ecfa86c'}
BLOCK = 26_576_636

def rpc(method, params):
    req = urllib.request.Request(os.environ.get('ETH_RPC_URL', 'http://localhost:8545'), data=json.dumps({'jsonrpc': '2.0', 'method': method, 'params': params, 'id': 1}).encode(),
                                 headers={'Host': 'localhost', 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=120))

def sel(sig):
    k = keccak.new(digest_bits=256); k.update(sig.encode()); return '0x' + k.hexdigest()[:8]

def register(p, rows, utc_start, utc_end, note):
    m = DS / '_manifest.csv'
    with open(m, 'a+', newline='') as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); hdr = next(csv.reader(f)); f.seek(0, os.SEEK_END)
        with open(m, 'rb') as g:
            g.seek(-1, os.SEEK_END); nl = g.read(1) == b'\n'
        if not nl: f.write('\n')
        vals = dict(canonical_path=str(p.relative_to(DS)), action='added', status='ok', rows=rows, utc_start=utc_start, utc_end=utc_end,
                    bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), note=NOTE + note)
        csv.writer(f).writerow([vals.get(h, '') for h in hdr]); f.flush(); os.fsync(f.fileno())

def store(kind, name, obj, rows, utc_start, utc_end, note):
    d = DS / 'mainnet' / kind / JOB; d.mkdir(parents=True, exist_ok=True)
    p = d / name
    if p.exists():
        print('exists, not overwriting', p); return p
    tmp = d / (name + '.' + uuid.uuid4().hex + '.tmp')
    with gzip.open(tmp, 'wt') as f: json.dump(obj, f)
    os.link(tmp, p); os.unlink(tmp)
    register(p, rows, utc_start, utc_end, note); print('stored', p); return p

if __name__ == '__main__':
    calls = []
    for pool, a in POLICIES.items():
        for fn in ['config()', 'is_killed()', 'AGGREGATOR()', 'POOL()', 'cached_A()']:
            req = [{'to': a, 'data': sel(fn)}, hex(BLOCK)]
            calls.append(dict(pool=pool, policy=a, function=fn, params=req, reply=rpc('eth_call', req)))
    store('rpc_snapshots', 'may26_btc_bank_fee_policies_eth_calls_at_26576636.json.gz', calls, len(calls),
          '2026-12-07T06:46:47Z', '2026-12-07T06:46:47Z', 'eth_call config(), is_killed(), AGGREGATOR(), POOL(), cached_A() of the three May26 BTC YBOraclizedPolicy contracts at block 26,576,636; reply as served')
    # static getters of the six pools (code version, coins, A, gamma, fees); failures are kept as served
    POOLS6 = {'wbtc_v21': '0xd9ff8396554a0d18b2cfbec53e1979b7ecce8373', 'cbbtc_v21': '0x83f24023d15d835a213df24fd309c47dab5beb32',
              'tbtc_v21': '0xf1f435b05d255a5dbde37333c0f61da6f69c6127', 'wbtc_v3': '0x313698667d7fdd6789a9bc70821309ff891e729a',
              'cbbtc_v3': '0x862cb4e988fb66e72f128d1183829f8c05b6c6a0', 'tbtc_v3': '0x4f52c3a81e33521e5a9a47fd9d3be475d2279c2e'}
    getters = [('version()', ''), ('coins(uint256)', 0), ('coins(uint256)', 1), ('A()', ''), ('gamma()', ''), ('fee()', ''), ('mid_fee()', ''),
               ('out_fee()', ''), ('fee_gamma()', ''), ('admin_fee()', ''), ('ma_time()', ''), ('allowed_extra_profit()', ''),
               ('adjustment_step()', ''), ('reserved_profit_fraction()', ''), ('donation_duration()', ''), ('MATH()', ''), ('VIEW()', ''),
               ('POLICY()', ''), ('fee_receiver()', ''), ('decimals()', '')]
    calls2 = []
    for pool, a in POOLS6.items():
        for fn, arg in getters:
            data = sel(fn) + (format(arg, '064x') if arg != '' else '')
            req = [{'to': a, 'data': data}, hex(BLOCK)]
            calls2.append(dict(pool=pool, address=a, function=fn, arg=arg, params=req, reply=rpc('eth_call', req)))
    store('rpc_snapshots', 'six_btc_pools_version_and_static_getters_eth_calls_at_26576636.json.gz', calls2, len(calls2),
          '2026-12-07T06:46:47Z', '2026-12-07T06:46:47Z', 'eth_call version(), coins(), A(), gamma(), fee(), mid_fee(), out_fee(), fee_gamma(), admin_fee(), ma_time(), MATH(), VIEW(), POLICY(), fee_receiver() etc. of the six BTC pools at block 26,576,636; reply as served (reverts kept)')
    logs = []
    for pool, a in POLICIES.items():
        for lo in range(26_465_000, BLOCK + 1, 10_000):
            hi = min(lo + 9_999, BLOCK)
            req = [{'address': a, 'fromBlock': hex(lo), 'toBlock': hex(hi)}]
            logs.append(dict(pool=pool, policy=a, params=req, reply=rpc('eth_getLogs', req)))
    n = sum(len(x['reply'].get('result', [])) for x in logs)
    store('logs', 'may26_btc_bank_fee_policies_all_logs_26465000_26576636.json.gz', logs, n,
          '2026-11-26T00:00:00Z', '2026-12-07T06:46:47Z', 'eth_getLogs of all topics of the three May26 BTC YBOraclizedPolicy contracts, blocks 26,465,000-26,576,636; reply as served')
