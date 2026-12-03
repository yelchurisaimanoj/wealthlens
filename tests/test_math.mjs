// Unit tests for site math against known values (mirrors pipeline/compute.py verify()).
const src = await import('node:fs').then(fs => fs.readFileSync(new URL('../site/js/app.js', import.meta.url), 'utf8'));
const math = src.slice(src.indexOf('/* math'));
const fn = new Function(math + '; return {cagr, xirr, sipFv, sipNeeded};')();
const { cagr, xirr, sipFv, sipNeeded } = fn;
const approx = (a, b, tol, name) => { if (Math.abs(a - b) > tol) { console.error('FAIL', name, a, '!=', b); process.exit(1); } console.log('ok', name, a.toFixed ? a.toFixed(6) : a); };

approx(cagr(200, 100, 365), 1.0, 0.01, 'cagr doubling');
approx(cagr(121, 100, 730), 0.10, 0.005, 'cagr 10% 2y');

const Y = 365.25 * 86400000;
approx(xirr([{ d: 0, a: -1000 }, { d: Y, a: 1100 }]), 0.10, 0.001, 'xirr simple 10%');
const fv2 = sipFv(10000, 10, 0.12, 0); approx(sipNeeded(fv2, 10, 0.12, 0), 10000, 1, 'sipNeeded inverts sipFv');
approx(sipFv(1000, 1, 0, 0), 12000, 0.5, 'sipFv zero return');
approx(sipFv(1000, 1, 0.12, 0), 1000 * ((Math.pow(1.12, 13 / 12) - Math.pow(1.12, 1 / 12)) / (Math.pow(1.12, 1 / 12) - 1)), 1, 'sipFv 1y formula');
console.log('ALL MATH TESTS PASSED');
