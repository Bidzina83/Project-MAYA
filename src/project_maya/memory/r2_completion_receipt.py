"""Pure validation of the independent W2-C eligibility witness."""
import math

from ..governance import ActionDeniedError


def require(ok,reason):
    if not ok: raise ActionDeniedError(reason)


def validate_receipt(receipt,expected,deadline):
    require(type(receipt) is dict and set(receipt)=={'join','timing'},'eligibility_shape')
    require(receipt['join']==expected,'eligibility_join')
    timing=receipt['timing']
    fields=('rename_started','final_verified','observer_closed','authorized')
    require(type(timing) is dict and set(timing)==set(fields)|{'deadline'},'eligibility_timing_shape')
    require(timing['deadline']==deadline and all(type(timing[k]) in (int,float) and math.isfinite(timing[k]) for k in fields),'eligibility_deadline')
    require(0<timing[fields[0]]<=timing[fields[1]]<=timing[fields[2]]<=timing[fields[3]]<=deadline,'eligibility_late')
    return receipt


def recoverable_publication(fault,actual,expected):
    return fault in ('observation_renamed','observation_final_readback') and actual==expected
