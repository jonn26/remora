from energy import report
from math import isclose
samples=[(0,3.6),(30,3.61),(60,3.62)]
control=[(0,3.61),(60,3.609)]
r=report(samples,.47,control)
assert isclose(r['delta_J'],.47*.5*(3.62**2-3.6**2))
assert isclose(r['net_storage_uW'],r['delta_J']*1e6/60)
assert r['estimated_added_DC_uW']>r['net_storage_uW']
assert isclose(r['slope_fit_uW'],r['net_storage_uW'])
assert isclose(report([(0,3.7),(1,3.7)],.47)['divider_uW'],3.7**2/.99)
for rec,c,dark in [([],1,None),([(0,0),(0,1)],.47,None),([(0,0),(1,float('nan'))],1,None),
                   (samples,0,None),(samples,.47,samples),(samples,.47,[(0,2),(1,1)])]:
    try:report(rec,c,dark)
    except ValueError:continue
    raise AssertionError((rec,c,dark))
print('Energy conversion, power, divider, matched dark run and invalid data tests passed.')
