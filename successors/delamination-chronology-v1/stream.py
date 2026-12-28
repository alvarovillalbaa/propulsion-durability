"""Past-only paired windows; future targets assigned only after observation pass."""
from fractions import Fraction as Q
import inherited


class Observer:
    def __init__(self,window):
        api=inherited.primary(); self.reset=api.Online(window); self.carry=api.Online(window)
    def push(self,observation):
        if set(observation)!={'N','block','coordinate_1e4mm'}: raise ValueError('only current observation fields admitted')
        reset_left,index=self.reset.push(observation)
        # Constant internal regression epoch: preserve source block metadata,
        # while the carry estimator intentionally does not reset at a switch.
        carry_left,other=self.carry.push({**observation,'block':1})
        if index!=other: raise ValueError('paired observer index differs')
        return [reset_left,carry_left,self.reset.rate(),self.carry.rate(),self.reset.mature(),self.carry.mature()]


def calculate(rows,window,horizon):
    api=inherited.primary(); observer=Observer(window); proof=[]; segment=-1; block=None
    for row in rows:
        if row[2]!=block: segment+=1; block=row[2]
        a,b,r,c,rm,cm=observer.push(api.observation(row)); proof.append([a,b,None,r,c,rm,cm,segment])
    target=0
    for i,row in enumerate(rows):
        target=max(target,i+1)
        while target<len(rows) and rows[target][0]<row[0]+horizon: target+=1
        proof[i][2]=target if target<len(rows) else -1
    return proof


def prefix(rows,cutoff,window):
    observer=Observer(window); api=inherited.primary(); result=None
    for row in rows:
        if row[0]<=cutoff: result=observer.push(api.observation(row))
    if observer.reset.previous!=cutoff: raise ValueError('registered prefix cutoff missing')
    return result


def isolation(rows,old_tape,window):
    api=inherited.primary(); results=[]
    for entry in old_tape['isolation']:
        index,cutoff=entry[:2]; baseline=prefix(rows,cutoff,window)
        for kind in api.MUTATIONS:
            if prefix(api.altered(rows,cutoff,kind),cutoff,window)!=baseline: raise ValueError('prefix observer changed:'+kind)
        results.append({'row_index':index,'cutoff_cycles':cutoff,'observer_state':baseline,'mutations':list(api.MUTATIONS)})
    return results
