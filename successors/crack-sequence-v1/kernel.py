"""Thresholded block flow and attained first-fracture prefixes."""
from fractions import Fraction as Q
from bounds import I, exp, log


def active(x, q2, eta2):
    if q2*x.lo >= eta2:
        return True
    if q2*x.hi < eta2:
        return False
    raise ValueError('threshold branch unresolved')


def flow(x, q2, duration, eta2):
    if q2 <= 0 or duration < 0 or eta2 < 0 or x.lo <= 0:
        raise ValueError('positive crack/rate and nonnegative duration/threshold')
    on = active(x, q2, eta2)
    return (x*exp(I(q2*duration)) if on else I(x)), on


def path(x0, eta, R, order, blocks, durations, protocol):
    if x0 <= 0 or eta < 0 or not 0 <= R < 1 or len(order) != len(set(order)) or set(order) != set(blocks):
        raise ValueError('positive crack and complete distinct block order')
    if any(u <= 0 or durations[k] < 0 for k, u in blocks.items()):
        raise ValueError('positive intensities and nonnegative durations')
    x = I(x0); untruncated = []; dose = Q(0); widths = []
    for key in order:
        q2 = ((1-R)*blocks[key])**2; before = x
        x, on = flow(x, q2, durations[key], eta*eta)
        dose += q2*durations[key] if on else 0
        untruncated.append({'block': key, 'threshold_active': on, 'start_x_dyadic': before.dump(), 'end_x_dyadic': x.dump()})
        widths.extend((before.hi-before.lo, x.hi-x.lo))
    untruncated_end = x.dump(); x = I(x0); elapsed = I(0); event = None; attained = []
    for key in order:
        if event is not None:
            attained.append({'block': key, 'status': 'UNEXECUTED', 'threshold_active': None, 'start_x_dyadic': None,
                             'end_x_dyadic': None, 'consumed_tau_dyadic': None})
            continue
        u = blocks[key]; q2 = ((1-R)*u)**2; critical = 1/(u*u); before = x; duration = durations[key]
        if u*u*x.lo >= 1:
            status = 'FRACTURE_AT_ENTRY'; consumed = I(0); on = None
        elif u*u*x.hi >= 1:
            raise ValueError('entry fracture branch unresolved')
        else:
            candidate, on = flow(x, q2, duration, eta*eta)
            if u*u*candidate.hi < 1:
                status = 'COMPLETED'; consumed = I(duration); x = candidate
            elif u*u*candidate.lo >= 1:
                if not on:
                    raise ValueError('inactive crack crossed fixed fracture barrier')
                status = 'FRACTURE_DURING_BLOCK'; consumed = log(I(critical)/x)/I(q2); x = I(critical)
                if consumed.lo < 0 or consumed.hi > duration:
                    raise ValueError('first crossing outside block')
            else:
                raise ValueError('end fracture branch unresolved')
        elapsed = elapsed+consumed
        attained.append({'block': key, 'status': status, 'threshold_active': on, 'start_x_dyadic': before.dump(),
                         'end_x_dyadic': x.dump(), 'consumed_tau_dyadic': consumed.dump()})
        widths.extend((before.hi-before.lo, x.hi-x.lo))
        if status != 'COMPLETED':
            event = {'type': status, 'block': key, 'global_tau_dyadic': elapsed.dump(), 'local_tau_dyadic': consumed.dump()}
            if elapsed.hi-elapsed.lo > Q(protocol['event_time_width_max_exact']):
                raise ValueError('event time width gate')
    if max(widths) > Q(protocol['state_width_max_exact']):
        raise ValueError('state width gate')
    return {'untruncated_blocks': untruncated, 'untruncated_end_x_dyadic': untruncated_end,
            'untruncated_active_dose_exact': str(dose), 'attained_blocks': attained,
            'outcome': 'NO_EVENT_BY_END' if event is None else event['type'], 'first_event': event,
            'attained_end_x_dyadic': x.dump(), 'attained_tau_dyadic': elapsed.dump(),
            'untruncated_continuation_is_attained_after_fracture': False}
