"""Shared bounded score accounting, distinct from both window implementations."""
from collections import Counter
from fractions import Fraction as Q
import inherited
import record

ARMS=['PERSISTENCE','RESET_RATE','CARRY_RATE']
PAIRS=[('RESET_RATE','PERSISTENCE'),('CARRY_RATE','PERSISTENCE'),('CARRY_RATE','RESET_RATE')]
RELATIONS=['ALL_TARGETS','SAME_SEGMENT','CROSSES_SEGMENT']
SUPPORT=['ALL_ESTIMATED','RATE_WINDOWS_MATURE']


class Pair:
    def __init__(self):
        _,totals=inherited.shared(); self.left=totals.Score(); self.right=totals.Score(); self.gap=totals.Score()
    def push(self,a,b):
        self.left.push(a); self.right.push(b); self.gap.push(abs(a)-abs(b))
    def result(self):
        left,right,gap=self.left.result(),self.right.result(),self.gap.result()['mean_signed_error_mm']
        status='NO_MATCHED_TARGETS' if gap is None else 'LEFT_LOWER_MAE' if gap[1]<0 else 'RIGHT_LOWER_MAE' if gap[0]>0 else 'EXACT_ZERO_GAP' if gap==[0,0] else 'UNRESOLVED_AT_SCORE_GRID'
        return {'left':left,'right':right,'paired_mean_absolute_error_gap_mm':gap,'status':status}


def summarize(rows,proof,groups,window):
    scores={(g,relation,support,a,b):Pair() for g in [-1]+list(range(len(groups)))
        for relation in RELATIONS for support in SUPPORT for a,b in PAIRS}
    coverage=Counter(); max_horizon=0
    for i,(row,tape) in enumerate(zip(rows,proof,strict=True)):
        rl,cl,target,reset,carry,rm,cm,segment=tape; rates={'PERSISTENCE':Q(0),'RESET_RATE':reset,'CARRY_RATE':carry}
        mature={'PERSISTENCE':True,'RESET_RATE':rm,'CARRY_RATE':cm}; coverage['source_rows']+=1
        relation='SOURCE_END_BEFORE_HORIZON' if target<0 else 'SAME_SEGMENT' if proof[target][7]==segment else 'CROSSES_SEGMENT'
        coverage[relation]+=1
        horizon=rows[target][0]-row[0] if target>=0 else None
        max_horizon=max(max_horizon,horizon or 0)
        errors={a:Q(row[3]-rows[target][3],10000)+r*horizon if target>=0 and r is not None else None for a,r in rates.items()}
        for arm,rate in rates.items():
            coverage[arm+'_available']+=rate is not None; coverage[arm+'_undefined']+=rate is None
            coverage[arm+'_negative_rate']+=rate is not None and rate<0; coverage[arm+'_scored']+=errors[arm] is not None
        if target<0: continue
        for a,b in PAIRS:
            if errors[a] is None or errors[b] is None: continue
            for g in [-1,segment]:
                for r in ['ALL_TARGETS',relation]:
                    scores[g,r,'ALL_ESTIMATED',a,b].push(errors[a],errors[b])
                    if mature[a] and mature[b]: scores[g,r,'RATE_WINDOWS_MATURE',a,b].push(errors[a],errors[b])
    result=[]
    for key,value in scores.items():
        g,relation,support,a,b=key
        result.append({'group':'RECORD' if g<0 else 'BLOCK','block_index':g,'target_relation':relation,
            'support':support,'arm_left':a,'arm_right':b,**value.result()})
    return {'coverage':dict(sorted(coverage.items())),'maximum_actual_horizon_cycles':max_horizon,'scores':result}


def legacy_parities(result,old):
    checked=0
    for g,group in [(-1,old['total'])]+[(i,b) for i,b in enumerate(old['blocks'])]:
        for support,stratum in [('ALL_ESTIMATED','all'),('RATE_WINDOWS_MATURE','mature')]:
            new=next(s for s in result['scores'] if s['block_index']==g and s['target_relation']=='SAME_SEGMENT'
                and s['support']==support and s['arm_left']=='RESET_RATE' and s['arm_right']=='PERSISTENCE')
            for side,arm in [('left','causal'),('right','persistence')]:
                before=next(s for s in group['scores'] if s['population']=='common_causal_support' and s['stratum']==stratum and s['arm']==arm)
                before={k:v for k,v in before.items() if k not in ['population','stratum','arm']}
                if record.strings(new[side])!=before: raise ValueError('same-segment old score parity differs')
                checked+=1
    return checked
