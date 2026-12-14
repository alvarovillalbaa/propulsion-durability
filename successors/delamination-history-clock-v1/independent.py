"""Check clipped figure support, donor optimality and target contrasts."""

from fractions import Fraction as Q
from itertools import combinations


def verify_readings(protocol, observations):
    m = protocol['figure']
    b = [sum(map(Q,m[k]))/2 for k in
         ('x_left_edges_pt','x_right_edges_pt','y_bottom_edges_pt','y_top_edges_pt')]
    x0,x1,y0,y1 = b
    half = Q(m['x_reading_half_width_pt'])
    pad = Q(m['y_reading_padding_mm'])
    profiles = {}
    assert observations['series'].keys()==m['series'].keys()
    grid = protocol['grid_high_cycles']
    for name, cards in observations['series'].items():
        assert cards.keys()==set(map(str,grid))
        assert cards['0']=={'mm':['0','0'],'paint':[]}
        endpoints = {0:(Q(0),Q(0))}
        for n in grid[1:]:
            row = cards[str(n)]
            expected_x = (x0*(m['x_range_cycles']-n)+x1*n)/m['x_range_cycles']
            a,b = map(Q,row['strip_pt'])
            assert (a,b)==(expected_x-half,expected_x+half)
            values = []
            for path in row['paint']:
                points = [tuple(map(Q,p)) for p in path]
                candidates = [y for x,y in points if a<=x<=b]
                for (x,y),(u,v) in combinations(points,2):
                    for boundary in (a,b):
                        if min(x,u)<boundary<max(x,u):
                            candidates.append(((u-boundary)*y+(boundary-x)*v)/(u-x))
                assert candidates
                values.extend(candidates)
            assert values
            scale = Q(m['y_range_mm'])/(y0-y1)
            # The outer edges of a convex hull are among the checked chords.
            lo,hi = y0*scale-max(values)*scale-pad, y0*scale-min(values)*scale+pad
            assert [lo,hi]==list(map(Q,row['mm'])) and hi-lo<=Q(m['maximum_ordinate_interval_width_mm'])
            endpoints[n]=(lo,hi)
        profiles[name]=[]
        for a,b in zip(grid,grid[1:]):
            pl,pu = endpoints[a]
            ql,qu = endpoints[b]
            low,high = ql-pu,qu-pl
            profiles[name].append([a,b,(low+high)/2,low,high])
    return profiles


def exposure(a,b,H):
    if H<=a:
        return Q(0)
    end=min(b,H)
    return (end-a)*(Q(1)-(a+end)/(2*Q(H)))


def calculate(a,b,fit,H):
    return Q(fit['rate_mm_per_cycle'])*(b-a) + Q(fit['transient_mm_per_cycle'])*exposure(a,b,H)


def fit_check(rows, fit, H):
    assert fit['horizon_cycles']==H
    loss, grad_base, grad_gain = Q(0), Q(0), Q(0)
    rate,gain = map(Q,(fit['rate_mm_per_cycle'],fit['transient_mm_per_cycle']))
    for a,b,y,_,_ in rows:
        error = calculate(a,b,fit,H)-y
        loss += error**2
        grad_base += (b-a)*error
        grad_gain += exposure(a,b,H)*error
    assert loss==Q(fit['donor_SSE_mm2'])
    assert rate>=0 and gain>=0 and grad_base>=0 and grad_gain>=0
    assert rate*grad_base==gain*grad_gain==0
    assert H>0 or gain==0
    return loss,H


def audit(protocol, readings, source):
    assert source['status']=='PASS'
    data = verify_readings(protocol,readings)
    assert data=={k:[[a,b,*map(Q,(v,l,h))] for a,b,v,l,h in r] for k,r in source['grid_rows'].items()}
    fit_checks = forecast_checks = intervals = 0
    durations={k:r['nominal_high_block_cycles'] for k,r in protocol['figure']['series'].items()}
    for fold, registered in zip(source['folds'],protocol['folds'],strict=True):
        train,test=fold['donors'],fold['targets']
        assert train==registered['donors'] and test==registered['targets'] and set(train).isdisjoint(test)
        assert fold['predictions'].keys()==set(test)
        D=durations[train[0]]
        rows=[r for k in train for r in data[k]]
        cards = fold['fit_candidates']
        optimum = min((fit_check(rows,f,D*k), n) for n,(f,k) in
                      enumerate(zip(cards,protocol['candidate_decay_donor_blocks'],strict=True)))
        assert fold['selected']==cards[optimum[1]]
        fit_check(rows,fold['constant'],0)
        fit_checks += len(cards)+1
        saved = fold['selected']
        H=saved['horizon_cycles']
        for name in test:
            p=fold['predictions'][name]
            rate_forecasts={}
            cases=(('constant',fold['constant'],0),('exposure',saved,H),('blocks',saved,Q(H*durations[name],D)))
            for arm,f,period in cases:
                forecast = [calculate(a,b,f,period) for a,b,*_ in data[name]]
                errors = [value-row[2] for value,row in zip(forecast,data[name],strict=True)]
                assert forecast==list(map(Q,p['forecasts_mm'][arm]))
                assert p['summary'][arm]=={'increment_MAE_mm':str(sum(map(abs,errors))/len(errors)),
                                           'worst_increment_mm':str(max(map(abs,errors))),
                                           'endpoint_signed_mm':str(sum(errors))}
                rate_forecasts[arm]=forecast
                forecast_checks+=len(forecast)
            bounds=[]
            for (_,_,_,lo,hi),x,y in zip(data[name],rate_forecasts['exposure'],rate_forecasts['blocks'],strict=True):
                possible = [lo,hi,*(v for v in (x,y) if lo<v<hi)]
                errors = [abs(x-v)-abs(y-v) for v in possible]
                bounds.append((min(errors),max(errors)))
            assert [sum(x)/len(x) for x in zip(*bounds,strict=True)]==list(map(Q,p['reading_sensitivity_mm']))
            assert Q(p['exposure_minus_blocks_MAE_mm'])==Q(p['summary']['exposure']['increment_MAE_mm'])-Q(p['summary']['blocks']['increment_MAE_mm'])
            intervals+=len(bounds)
    return {'status':'PASS','freeze_sha256':source['freeze_sha256'],'figure_intervals':sum(map(len,data.values())),
            'fit_optimality_checks':fit_checks,'forecast_checks':forecast_checks,'sensitivity_terms':intervals}
