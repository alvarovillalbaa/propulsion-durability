"""Floating proposal discovery adapted from the pinned EN02 simplex antecedent; no outcome is accepted here."""
class Tableau:
    def __init__(self,A,b,c,epsilon=1e-10,maximum_pivots=2000):
        self.epsilon=epsilon; self.maximum_pivots=maximum_pivots
        self.m=len(b); self.n=len(c); m,n=self.m,self.n
        self.B=list(range(n,n+m)); self.N=list(range(n))+[-1]; self.pivots=0
        self.d=[list(map(float,row))+[-1.,float(rhs)] for row,rhs in zip(A,b,strict=True)]
        self.d+=[[-float(v) for v in c]+[0.,0.],[0.]*n+[1.,0.]]
    def pivot(self,r,s):
        d=self.d; factor=1/d[r][s]; m,n=self.m,self.n
        pivot=d[r]
        for i in range(m+2):
            if i==r: continue
            row=d[i]; coefficient=row[s]*factor
            for j in range(n+2):
                if j!=s: row[j]-=pivot[j]*coefficient
        for j in range(n+2):
            if j!=s: pivot[j]*=factor
        for i in range(m+2):
            if i!=r: d[i][s]*=-factor
        pivot[s]=factor; self.B[r],self.N[s]=self.N[s],self.B[r]; self.pivots+=1
        if self.pivots>self.maximum_pivots: raise ValueError('LP seed pivot budget')
    def phase(self,which):
        m,n=self.m,self.n; objective=m+1 if which==1 else m
        while True:
            columns=[j for j in range(n+1) if not(which==2 and self.N[j]==-1)]
            s=min(columns,key=lambda j:(self.d[objective][j],self.N[j]))
            if self.d[objective][s]>=-self.epsilon: return True
            choices=[i for i in range(m) if self.d[i][s]>self.epsilon]
            if not choices: return False
            r=min(choices,key=lambda i:(self.d[i][n+1]/self.d[i][s],self.B[i])); self.pivot(r,s)
    def solve(self):
        m,n=self.m,self.n; r=min(range(m),key=lambda i:self.d[i][n+1])
        if self.d[r][n+1]<-self.epsilon:
            self.pivot(r,n)
            if not self.phase(1) or abs(self.d[m+1][n+1])>self.epsilon: raise ValueError('LP seed infeasible')
            if -1 in self.B:
                r=self.B.index(-1); columns=[j for j in range(n+1) if self.N[j]!=-1 and abs(self.d[r][j])>self.epsilon]
                if columns: self.pivot(r,min(columns,key=lambda j:self.N[j]))
        if not self.phase(2): raise ValueError('LP seed unbounded')
        x=[0.]*n
        for i,v in enumerate(self.B):
            if 0<=v<n: x[v]=self.d[i][n+1]
        return x,[v-n for v in self.N if n<=v<n+m],[v for v in self.B if 0<=v<n]
