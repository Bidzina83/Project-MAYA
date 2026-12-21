"""Pure validation of the independent W2-C eligibility witness."""
import math
import hashlib

from ..governance import ActionDeniedError


def require(ok,reason):
    if not ok: raise ActionDeniedError(reason)


def validate_receipt(receipt,expected,deadline):
    require(type(receipt) is dict and set(receipt)=={'join','timing'},'eligibility_shape')
    require(receipt['join']==expected,'eligibility_join')
    timing=receipt['timing']
    fields=('rename_started','final_verified','observer_closed','authorized')
    require(type(timing) is dict and set(timing)==set(fields)|{'deadline'},'eligibility_timing_shape')
    require(type(deadline) in (int,float) and math.isfinite(deadline) and timing['deadline']==deadline and all(type(timing[k]) in (int,float) and math.isfinite(timing[k]) for k in fields),'eligibility_deadline')
    require(0<timing[fields[0]]<=timing[fields[1]]<=timing[fields[2]]<=timing[fields[3]]<=deadline,'eligibility_late')
    return receipt


def recoverable_publication(fault,actual,expected):
    return fault in ('observation_renamed','observation_final_readback') and actual==expected


def observation_readback(evidence,actual,expected,at,deadline):
    """Record the observation before deciding whether its readback was timely."""
    evidence['readback_at']=at
    evidence['final_readback_sha256']=hashlib.sha256(actual).hexdigest() if isinstance(actual,bytes) else None
    evidence['exact_readback']=isinstance(actual,bytes) and actual==expected
    fault=evidence['publisher_error']
    require(evidence['exact_readback'],'independent_observation_readback')
    require(evidence['rename_completed'] is True,'observation_rename_unverified')
    require(fault is None or recoverable_publication(fault,actual,expected),'observation_publication_failed')
    evidence['timing']['final_verified']=at
    require(at<=deadline,'observation_readback_deadline')
    return evidence['final_readback_sha256']


def validate_admission(receipt,expected,deadline,trace,lock_keys):
    """One common join for the parent and every later history admission."""
    closure=trace.get('closure')
    require(type(closure) is dict and set(closure)=={'locks','unlocks','closed','audit_closed'},'observer_lock_evidence')
    require(closure['locks']==lock_keys and closure['unlocks']==list(reversed(lock_keys)) and closure['closed'] is True and closure['audit_closed'] is True,'observer_lock_evidence')
    require(expected['final_readback_sha256']==expected['observation_sha256'] and trace['final_readback_sha256']==expected['observation_sha256'],'observer_final_identity')
    require(trace['publication']['exact_readback'] is True and trace['publication']['rename_completed'] is True and trace['publication']['publisher_error'] in (None,'observation_renamed','observation_final_readback') and 'completion_error' not in trace['publication'],'observer_publication_identity')
    require(trace['publication']['expected_sha256']==expected['observation_sha256'] and trace['publication']['timing']==trace['timing'],'observer_publication_identity')
    require(trace['publication']['readback_at']==trace['timing']['final_verified'] and trace['publication']['final_readback_sha256']==expected['observation_sha256'],'observer_readback_identity')
    receipt=validate_receipt(receipt,expected,deadline)
    require(trace['timing']=={k:receipt['timing'][k] for k in ('rename_started','final_verified','observer_closed')},'eligibility_trace_identity')
    return receipt
