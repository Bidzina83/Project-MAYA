"""Finite design-to-command mapping. Pure data: no operation execution."""

CASES=[]


def add(cid,fixture,action,fault,check,**extra):
    CASES.append(dict(id=cid,fixture=fixture,action=action,fault=fault,check=check,**extra))


for i,(fault,b,pending) in enumerate([
    ('intent_raise',0,0),('intent_drop',0,0),('pending_abort',0,0),
    ('decision_raise',0,1),('decision_drop',0,1),('pre_read_missing',0,1),('decision_duplicate',0,1),('decision_foreign',0,1),('pre_read_raise',0,1),
    ('cancel_before_marker',0,1),('expire_before_marker',0,1),('marker_abort',0,1),('marker_after',1,1),
    ('marker_read_raise',1,1),('terminal_raise',1,1),('terminal_read_raise',1,1),('receipt_create',1,1),('receipt_read',1,1),('ack_abort',1,1),('ack_readback',1,0)],1):
    add(f'S05.{i:02}','E','bind',fault,'blocked',binding=b,pending=pending)
for i,(fixture,op) in enumerate([('B','import'),('A','refresh'),('AB','remove'),('AB','backup'),('K','restore')],21):
    add(f'S05.{i:02}',fixture,op,'intent_drop','blocked',mutation=0,pending=0)
for i,(fixture,op) in enumerate([('B','import'),('A','refresh'),('AB','remove'),('AB','backup'),('K','restore')],26):
    add(f'S05.{i:02}',fixture,op,'terminal_raise','blocked',mutation=1,pending=1)

for suffix,fixture,edit,reason in [
    ('a','A','start_missing','missing_started'),('b','A','start_invalid','started_format'),('c','A','close_missing','missing_closed'),('d','A','close_invalid','closed_format'),
    ('e','A','terminal_missing','audit_sequence'),('f','A','terminal_invalid','audit_format'),('g','B','binding_receipt_missing','missing_receipt'),('h','T','restore_receipt_invalid','receipt_format'),
    ('i','A','observation_missing','missing_observed'),('j','A','observation_invalid','observed_format'),('k','A','history_missing','origin_missing'),('l','A','origin_missing','origin_or_tip_missing'),
    ('m','B','binding_receipt_invalid','receipt_format'),('n','A','physical_mismatch','physical_fingerprint')]:
    add('C01'+suffix,fixture,'corrupt',edit,'refuse',checkpoint=reason)
for suffix,fixture,edit,reason in [
    ('a','A','terminal_duplicate','audit_sequence'),('b','A','operation_foreign','closed_identity'),('c','A','actor_foreign','actor_identity'),('d','A','config_foreign','config_identity'),
    ('e','A','collection_foreign','collection_identity'),('f','A','command_foreign','command_identity'),('g','A','audit_foreign','audit_locator'),('h','A','audit_outside','audit_locator'),
    ('i','T','set_incomplete','observation_join'),('l','H','predecessor_missing','history_gap'),('m','H','fork','history_fork'),('n','H','tip_missing','origin_or_tip_missing'),
    ('o','H','tip_old','history_fork'),('p','A','namespace_foreign','profile_mismatch'),('q','A','policy_foreign','policy_identity')]:
    add('C02'+suffix,fixture,'corrupt',edit,'refuse',checkpoint=reason)
add('C02j','K','restore','start_2','blocked',mutation=0,pending=0,unrelated='eligible')
add('C02k','K','restore','manifest_short','blocked',mutation=0,pending=0,unrelated='blocked')

add('C03a','E','bind','ack_readback','plausible_close',binding=1,pending=0)
for suffix,fault,eligible in [('b','observer_absent',False),('c','observation_short',False),('d','observation_flush',False),('e','observation_rename',False),('f','observation_renamed',True),('g','observation_final_readback',True),('h','observation_temporary_readback',False),('i','observation_close',False)]:
    add('C03'+suffix,'A','refresh',fault,'eligible' if eligible else 'blocked',mutation=1,pending=0)
for suffix,fixture,op,fault in [('a','AB','backup','close_2'),('b','K','restore','close_2'),('c','K','restore','close_drop_3')]:
    add('C04'+suffix,fixture,op,fault,'blocked',mutation=1,pending=0)
add('C04d','T','corrupt','backup_close_missing','refuse',checkpoint='missing_closed')

for suffix,fixture,workflow in [('a','E','healthy_binding'),('b','AB','healthy_restore'),('c','AD','healthy_reconcile'),('d','A','healthy_unchanged'),('e','A','healthy_other_profile')]:
    add('C05'+suffix,fixture,'workflow',None,workflow)
add('C06a','A','refresh','report_before_ack','blocked',mutation=1,pending=1)
add('C06b','A','refresh','summary_raise','eligible',mutation=1,pending=0)
add('C06c','E','bind','kill_before','forced',binding=0)
add('C06d','A','refresh','kill_after','forced',mutation=1)
for suffix,fixture,mode,expected in [('e','A','committed','committed'),('f','E','unchanged','unchanged'),('g','A','no_grant','governance.no_matching_rule'),('h','K','missing_member','governance.no_matching_rule'),('i','A','wrong_id','scope_mismatch'),('j','A','inspection_audit','audit_pre_effect_failed'),('k','A','busy','collection_busy'),('l','A','wal','sidecar_unresolved'),('m','A','shm','sidecar_unresolved'),('n','A','journal','sidecar_unresolved'),('o','A','inspection_read','inspection_readback')]:
    add('C06'+suffix,fixture,'inspection',mode,'reconcile',expected=expected)

CASES.sort(key=lambda r:(0 if r['id'].startswith('S05') else 1,r['id']))
IDS=[f'S05.{i:02}' for i in range(1,31)]+[f'C0{n}{chr(97+i)}' for n,count in enumerate((14,17,9,4,5,15),1) for i in range(count)]
assert [r['id'] for r in CASES]==IDS
for row in CASES:
    row['assertions']=['exact_startup_scope','independent_owner_lifecycle','retained_evidence','prior_integrity']
    row['assertions']+=['verified_copy_reference_readback','closed_original_preservation','inspection_residue_admission']
    row['assertions']+=['inspection_access_boundary','command_deadline_binding','independent_copy_io_evidence']
    row['assertions']+=['typed_file_event_validation','timely_independent_eligibility_receipt']
    if row['id']=='C05e': row['assertions']+=['existing_observation_missing_eligibility_restart_refusal']
    if row['id'] in ('C03f','C03g'): row['assertions']+=['existing_final_exact_readback_no_republication']
    if row['check'] in ('blocked','plausible_close','refuse','forced'):
        row['assertions']+=['normal_restart_refusal','unchanged_failure_evidence']
    if row['action'] in ('backup','restore') or row['fixture']=='T' or row.get('fault')=='missing_member':
        row['assertions']+=['full_affected_set','member_restart_refusal_or_verified_publication']
    if row['action']=='bind': row['assertions']+=['consumed_approval','marker_attempt_and_effect']
    if row['action'] in ('import','refresh','remove'): row['assertions']+=['commit_count','catalog_provenance_fts']
    if row['id'].startswith('C03'): row['assertions']+=['acknowledgement','exact_completion_boundary']
    if row['check']=='reconcile': row['assertions']+=['exact_inspection_authority','read_only_observation','physical_preservation']
    if row['check']=='forced': row['assertions']+=['actual_owned_process_exit','prestop_state_and_wal','no_postexit_sql']
    if row['check'].startswith('healthy_'): row['assertions']+=['verified_completion','fresh_governed_restart']
