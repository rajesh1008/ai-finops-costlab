"""Offline financial forest; causal links are not allocation edges."""
from dataclasses import dataclass
from decimal import Decimal
from collections import defaultdict, deque

Scope = tuple[str, str, str]  # tenant, product, business session

@dataclass(frozen=True)
class Run:
    scope: Scope
    run_id: str
    parent: str | None = None

@dataclass(frozen=True)
class Attempt:
    scope: Scope
    run_id: str
    attempt_id: str
    cost: Decimal | None
    retry: bool = False

@dataclass(frozen=True)
class Totals:
    known: Decimal = Decimal(0)
    unknown: int = 0
    attempts: int = 0
    retry_known: Decimal = Decimal(0)
    def __add__(self, other):
        return Totals(self.known+other.known, self.unknown+other.unknown,
                      self.attempts+other.attempts, self.retry_known+other.retry_known)


def summarize(runs, attempts):
    """Validated snapshot, single financial parent per run. No claim of completeness.

    Identical attempt records replay idempotently. Conflicts require upstream
    revision resolution; distinct retry attempts retain distinct identities.
    Unknown costs survive rollup. Missing run declarations are rejected rather
    than creating artificial parents. Caller must authenticate scope upstream.
    """
    nodes = {}
    def validate_scope(s):
        if len(s)!=3 or any(not isinstance(x,str) or not x.strip() for x in s):
            raise ValueError('invalid scope')
    for r in runs:
        validate_scope(r.scope)
        if not r.run_id.strip(): raise ValueError('blank run')
        k=(r.scope,r.run_id)
        if k in nodes and nodes[k]!=r: raise ValueError('conflicting run declaration')
        nodes[k]=r
    children=defaultdict(int)
    parents={}
    own={k:Totals() for k in nodes}
    for k,r in nodes.items():
        if r.parent is not None:
            p=(r.scope,r.parent)
            if p not in nodes: raise ValueError('undeclared parent')
            parents[k]=p
            children[p]+=1
    seen={}
    for a in attempts:
        validate_scope(a.scope)
        if not a.attempt_id.strip(): raise ValueError('blank attempt')
        k=(a.scope,a.run_id); identity=(a.scope,a.attempt_id)
        if k not in nodes: raise ValueError('undeclared run')
        if a.cost is not None and (not isinstance(a.cost,Decimal) or not a.cost.is_finite() or a.cost<0):
            raise ValueError('invalid cost')
        if identity in seen:
            if seen[identity]!=a: raise ValueError('conflicting attempt')
            continue
        seen[identity]=a
        v=a.cost if a.cost is not None else Decimal(0)
        own[k]+=Totals(v,int(a.cost is None),1,v if a.retry else Decimal(0))
    roll=dict(own)
    q=deque(k for k in nodes if not children[k]); visited=0
    while q:
        k=q.popleft(); visited+=1
        if k in parents:
            p=parents[k]; roll[p]+=roll[k]; children[p]-=1
            if children[p]==0: q.append(p)
    if visited!=len(nodes): raise ValueError('cycle')
    sessions=defaultdict(Totals)
    for k in nodes:
        if k not in parents: sessions[k[0]]+=roll[k]
    return roll,dict(sessions)
