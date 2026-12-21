"""W2-C synthetic acceptance runner. Default off; review before any execution."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs/architecture'; OUT=ROOT/'.codex-build/r2-w2c-gate-continuation-1'
MAP=DOC/'maya_r2_w2c_gate_continuation_mapping.json'; FREEZE=DOC/'maya_r2_w2c_gate_continuation_source_freeze.json'; APPROVAL=DOC/'maya_r2_w2c_gate_continuation_approval.json'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'
sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
from r2_w2c_cases import CASES, IDS
import r2_w1_approval_file as approval
from r2_w1_manual_input import release_process_handle
from project_maya.memory.r2_recovery import CommandAuthority, History, read, publish, sha, facts, sidecars, encoded, digest
from project_maya.memory.r2_snapshot_owner import Ownership
from project_maya.memory.r2_inspection import reference_connection
from project_maya.pilot_model_gate import DurablePilotAudit

ACTOR='synthetic-operator'; ACME='What are Acme payment terms?'; BEACON='What are Beacon delivery terms?'
CORPUS={'acme.txt':b'Acme PO1042: payment within 30 days of invoice.', 'beacon.txt':b'Beacon PO2001: delivery within 7 calendar days of confirmation.', 'denied.txt':b'Acme private account DENIED_PB_CANARY. Payment within 90 days.'}
REFRESH=b'Acme PO1042: payment within 45 days of invoice.'


def rule(cap,target,op): return dict(capability=cap,target=str(target),operation=op,actor_id=ACTOR,decision='allow',reason_code='governance.policy_rule')
def rid(name,raw): return 'business:v2:'+digest(name.encode())+':'+digest(raw)+':0'
def dbpath(p): return Path(p)/'business.sqlite3'
def key(p): return digest(os.path.normcase(str(p)).encode())


def policies():
    rules=[rule('memory.read','business_document','search')]
    for name,raw in CORPUS.items():
        rules.extend([rule('memory.ingest',name,'import'),rule('memory.write',name,'remove')])
        for data in (raw,REFRESH) if name=='acme.txt' else (raw,):
            for op in ('remember','delete'): rules.append(rule('memory.write',rid(name,data),op))
            if name!='denied.txt': rules.append(rule('memory.read',rid(name,data),'recall'))
    rules.append(rule('memory.ingest','acme.txt','refresh'))
    rules.extend(rule('memory.write','collection',op) for op in ('verify','backup','restore'))
    return rules


def inspect_file(path,*,deadline=None):
    parent=path.parent.parent; owner=Ownership(parent.parent/'state',parent)
    owner.verified_inspection=True
    owner.inspection_deadline=deadline if deadline is not None else time.monotonic()+90
    from check_r2_w2c_readonly import trace_connections, trace_files
    events=[]; file_events=[]; sql_events=[]
    with owner.acquire((path,),profile='independent-synthetic-reference'):
        with trace_connections() as sql_events, trace_files(owner,[path],file_events):
            result=inspect_reference_locked(owner,path,observe=lambda event,value:events.append({'event':event,'value':value}))
    assert not owner._held and not owner.unresolved,'reference_cleanup'
    assert_copy_trace(events,sql_events,file_events,[path],owner.parent/'.r2-inspection')
    evidence=parent.parent/'retained'/('reference-'+uuid4().hex+'.json')
    publish(evidence,{'original':str(path),'events':events,'sql':sql_events,'files':file_events})
    return result


def assert_copy_trace(events,sql,files,originals,scratch):
    from r2_w2c_completion_evidence import validate_file_events
    creates=[e for e in events if e['event']=='copy_created']
    assert len(creates)==sum(e['event']=='open' for e in sql)==sum(e['event']=='close' for e in sql),'copy_connection_join'
    assert len(creates)==sum(e['event']=='copy_cleanup' and e['value'] is True for e in events),'copy_cleanup_join'
    assert len(creates)==sum(e['event']=='inspection_file_boundary' for e in events),'copy_boundary_join'
    assert all('/.r2-inspection/' in e['uri'] and e['uri'].endswith('?mode=ro') for e in sql if e['event']=='attempt'),'copy_uri'
    validate_file_events(files,originals,scratch)
    assert len(creates)==sum(e['event']=='os.remove' and e['role']=='scratch' and e['path'].endswith('inspection.sqlite3') for e in files),'copy_removal_join'


def inspect_reference_locked(owner,path,**kwargs):
    if not path.exists(): return None
    assert not sidecars(path), 'sidecar_state_not_inspectable'
    before=sha(path)
    with reference_connection(owner,path,**kwargs) as db:
        value={'metadata':dict(db.execute('SELECT key,value FROM memory_metadata')),
               'sources':{k:json.loads(v) for k,v in db.execute('SELECT source_id,source_json FROM r2_sources')},
               'records':{k:json.loads(v) for k,v in db.execute('SELECT record_id,document_json FROM memory_records')},
               'fts':[list(r) for r in db.execute('SELECT record_id,content FROM memory_records_fts ORDER BY record_id')],
               'pending':[r[0] for r in db.execute('SELECT operation_id FROM r2_pending')],
               'integrity':db.execute('PRAGMA integrity_check').fetchone()[0]}
    assert sha(path)==before and not sidecars(path),'inspection_changed'
    return value


def logical(state):
    return {'sources':[state['sources'][i] for i in sorted(state['sources'])], 'records':[state['records'][i] for i in sorted(state['records'])], 'fts':state['fts']}


def evidence_state(state):
    if state is None: return None
    return {'id':state['metadata']['r2_collection_id'],'authority':state['metadata']['r2_authority'],'pending':state['pending'],'logical':digest(encoded(logical(state))),'integrity':state['integrity']}


def catalog(state,expected):
    assert state and state['integrity']=='ok'
    assert set(state['sources'])=={digest(n.encode()) for n in expected}
    rids=set(); fts=[]
    for name,(raw,revision,active) in expected.items():
        sid=digest(name.encode()); source=state['sources'][sid]
        assert source['source_id']==sid and source['revision']==revision and source['active'] is active and source['source_path']==name
        assert source['source_hash']==source['original_sha256']==digest(raw)
        assert source['byte_count']==len(raw) and source['extractor_version']=='project-maya.business-memory.v2' and source['classification']=='internal' and source['trust_score']==0.8 and source['retention']=='operator_managed'
        if not active: assert source['text'] is None; continue
        assert source['text']==raw.decode(); record_id=rid(name,raw); rids.add(record_id); record=state['records'][record_id]
        assert record['id']==record_id and record['content']==raw.decode() and record['source_id']==sid and record['revision']==revision and record['start']==0 and record['end']==len(raw)
        assert record['source_path']==name and record['source_hash']==record['chunk_hash']==digest(raw) and record['chunk_index']==0 and record['extractor_version']=='project-maya.business-memory.v2' and record['category']=='business_document' and record['trust_score']==0.8
        fts.append([record_id,raw.decode().strip()])
    assert set(state['records'])==rids and state['fts']==sorted(fts)


class CaseRun:
    def __init__(self,row,run_id):
        self.row=row; self.id=row['id']; self.run_id=run_id; self.serial=0; self.jobs=[]; self.base=OUT/(self.id+'-fixture'); self.base.mkdir()
        self.state=self.base/'state'; (self.state/'ownership').mkdir(parents=True); self.parent=self.base/'collections'; self.parent.mkdir(); self.edits=self.base/'retained'; self.edits.mkdir()

    def launch(self,f,action,*,fault=None,approval_mode=None,inspection=None,**args):
        self.serial+=1; label=f'{self.id}-{self.serial:03}-{action}'; root=OUT/label; root.mkdir()
        policy=root/'policy.json'; publish(policy,f['policy'])
        req={'action':action,'fault':fault,'config':f['config'],'config_pin':f['pin'],'approval_file':approval_mode is not None,'run_id':self.run_id,'label':label,**args}
        publish(root/'command.json',req)
        public={k:v for k,v in f.items() if k not in ('expected','backup_expected')}
        targets=[f['target']]
        if action=='backup': targets.append(str(dbpath(args['destination'])))
        elif action=='restore': targets.extend(str(dbpath(args[k])) for k in ('backup','destination'))
        elif action=='enroll_restore': targets=[args['receipt']['source_path'],str(dbpath(args['receipt']['backup_path'])),args['receipt']['restored_path']]
        start=time.monotonic()
        deadline=min(start+90,getattr(self,'deadline',start+90))
        spec={'fixture':public,'command_sha256':sha(root/'command.json'),'policy_path':str(policy),'policy_pin':sha(policy),'inspection_deadline':deadline,
              'observer_rules':[rule('memory.read',p,'reconcile') for p in sorted(targets)]}
        if inspection is not None: spec['inspection']=inspection
        publish(root/'startup-authority.json',spec); pin=sha(root/'startup-authority.json')
        out=(root/'console.txt').open('xb'); err=(root/'stderr.txt').open('xb')
        env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOME') if k in os.environ}
        try: p=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'scripts/r2_w2c_host.py'),str(root),pin,str(OUT)],stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env)
        except BaseException: out.close(); err.close(); raise
        job={'root':root,'f':f,'p':p,'out':out,'err':err,'start':start,'deadline':deadline,'pin':pin,'mode':approval_mode,'fault':fault,'command':req}
        self.jobs.append(job); return job

    def finish(self,job,*,observer_fault=None,force=None,expect_fault=None):
        p=job['p']; root=job['root']; start=job['start']; limit=job['deadline']; seen=0; submitted=False; c=None; note=None; forced=False; missed=False
        try:
            while p.poll() is None:
                raw=(root/'console.txt').read_bytes(); print(raw[seen:].decode(),end='',flush=True); seen=len(raw)
                if note is None and b'Approval expired.' in raw: note=time.monotonic()
                if job['mode'] and not submitted and (root/'challenge.json').exists():
                    _,c,cr=approval.current(root/'challenge.json',OUT); review=dict(c['review']); review.pop('policy_sha256'); assert encoded(review) in raw.splitlines()
                    approval.display_receipt(root,c,cr,time.monotonic()); submitted=True; limit=min(limit,c['opened']+45)
                    if job['mode']=='human':
                        from r2_w2c_window_b_scope import submission_command
                        print(submission_command(root/'challenge.json',c['nonce']),flush=True)
                    else: approval.submit(root/'challenge.json',c['nonce'],run_root=OUT)
                if c and job['fault']=='expire_before_marker' and time.monotonic()>=c['opened']+34 and note is None: missed=True; raise TimeoutError('expiry_notification')
                if force and (root/'barrier.json').is_file():
                    barrier=read(root/'barrier.json'); assert barrier['pid']==p.pid and barrier['name']==force
                    assert Path(job['f']['target']+'-wal').stat().st_size>0
                    if force=='kill_before': assert barrier['state']['authority']=='unbound' and len(barrier['state']['pending'])==1
                    else: assert len(barrier['state']['pending'])==1
                    assert barrier['state']['pending']==[barrier['operation_id']] and barrier['wal_sha256']==sha(Path(job['f']['target']+'-wal'))
                    phases=[x['event_type'] for x in barrier['audit_events'] if x['event_type'].startswith('r2.memory.')]
                    events=[x['event'] for x in barrier['trace']]
                    if force=='kill_before':
                        assert phases==['r2.memory.intent','r2.memory.decision'] and 'bind_commit_attempt' not in events and 'bind_commit' not in events
                        assert read(root/'consumed.json')['outcome']=='approved'
                    else:
                        assert phases==['r2.memory.intent'] and events.count('mutation_commit')==1 and events.count('mutation_commit_attempt')==1
                    assert 'unlock' not in events and events.count('fault')==1
                    p.kill(); forced=True; p.wait(timeout=10); break
                if time.monotonic()>=limit: missed=True; raise TimeoutError('host_deadline')
                time.sleep(.02)
            exited=time.monotonic(); raw=(root/'console.txt').read_bytes(); print(raw[seen:].decode(),end='',flush=True)
            if note is None and b'Approval expired.' in raw: note=time.monotonic()
        finally:
            if p.poll() is None: forced=True; p.kill(); p.wait(timeout=10)
            handle=release_process_handle(p); job['out'].close(); job['err'].close(); closed=time.monotonic(); self.jobs.remove(job)
            publish(root/'runner.json',{'pid':p.pid,'exit':p.returncode,'forced':forced,'handle_closed':handle,'capture_closed':job['out'].closed and job['err'].closed,'start':start,'exit_observed':locals().get('exited'),'closed_at':closed,'notification':note,'deadline':limit})
        assert handle and not missed and closed<=limit and forced==bool(force)
        if c and job['fault']=='expire_before_marker': assert note is not None and note<=c['opened']+34 and closed<=c['opened']+45
        if forced:
            assert Path(job['f']['target']+'-wal').is_file() and not (root/'owner-closed.json').exists()
            return {'forced':True,'operation_id':read(root/'barrier.json')['operation_id'],'root':root}
        if not (root/'report.json').is_file():
            raise RuntimeError(f'host_report_missing: exit={p.returncode}; retained stderr={root / "stderr.txt"}')
        rep=read(root/'report.json'); assert rep['pid']==p.pid and rep['authority_sha256']==job['pin'] and rep['cleanup_verified'] and not rep['forbidden_attempts']
        assert p.returncode==(0 if 'result' in rep else 2)
        if expect_fault: assert rep['fault_hits']==[expect_fault],rep['fault_hits']
        elif job['fault']: assert rep['fault_hits']==[job['fault']],rep['fault_hits']
        else: assert not rep['fault_hits']
        assert not any(e['event']=='sql_attempt' and e['kind']=='unknown' for e in rep['trace'])
        for e in rep['trace']:
            if e['event']=='sqlite_connect' and '?mode=ro' in e['path']:
                assert '/.r2-inspection/' in e['path'].replace('\\','/'),'direct_authoritative_read_only_open'
        assert all(e['value'] is True for e in rep['trace'] if e['event']=='inspection_copy_cleanup'),'copy_cleanup'
        if job['command']['action']=='read':
            denied=rid('denied.txt',CORPUS['denied.txt']); sid=digest(b'denied.txt')
            assert not any(e['event']=='sql_rows' and (denied in e['ids'] or sid in e['ids']) for e in rep['trace'] if e.get('seq') in {x['seq'] for x in rep['trace'] if x['event']=='protected_read'})
        if observer_fault is not None: assert (root/'owner-closed.json').is_file(),'observer_boundary_not_reached'
        if (root/'owner-closed.json').exists() and observer_fault!='observer_absent':
            owner_record=read(root/'owner-closed.json'); f=job['f']; owner=Ownership(Path(f['state']),Path(f['parent'])); h=History(owner,OUT)
            owner.verified_inspection=True; inspection_events=[]
            owner.inspection_deadline=limit
            owner.inspection_observe=lambda event,value:inspection_events.append({'event':event,'value':value})
            m=h.manifest(owner_record['operation_id']); targets=[Path(x['path']) for x in m['members']]; hits=[]
            def fault_step(name):
                if name==observer_fault:
                    hits.append(name)
                    if name in ('observation_short','observation_temporary_readback'): return False
                    raise OSError(name)
            audit=DurablePilotAudit(root/'observer-audit.jsonl')
            from check_r2_w2c_readonly import trace_connections, trace_files
            from r2_w2c_completion_evidence import observe_owner_locks
            files=[]; sql=[]; closure={}; timing={}; publication={'timing':timing,'publisher_error':None,'rename_completed':False,'exact_readback':False,'final_readback_sha256':None}; completed=False
            try:
                with observe_owner_locks(owner,targets,f['profile'],closure), owner.acquire(targets,profile=f['profile']):
                    with trace_connections() as sql, trace_files(owner,targets,files):
                        h.step=fault_step
                        h.complete(m,runner=read(root/'runner.json'),owner_record=owner_record,maintenance_audit=audit,rules=read(root/'startup-authority.json')['observer_rules'],before_observation=lambda:assert_copy_trace(inspection_events,sql,files,targets,owner.parent/'.r2-inspection'),publication_evidence=publication)
                assert time.monotonic()<=limit and not owner._held and not owner.unresolved,'observer_cleanup_deadline'
                assert_copy_trace(inspection_events,sql,files,targets,owner.parent/'.r2-inspection')
                publication_fault=publication['publisher_error']
                assert observer_fault in (None,'summary_raise',publication_fault)
                if publication_fault:
                    assert hits==[publication_fault]
                    publish(root/'observer-error.json',{'fault':publication_fault,'type':'OSError','independent_readback':True})
                completed=True
            except Exception as exc:
                publication['completion_error']={'type':type(exc).__name__,'reason':str(exc)}
                if observer_fault not in ('observation_short','observation_flush','observation_rename','observation_temporary_readback','observation_close') or hits!=[observer_fault]: raise
                assert_copy_trace(inspection_events,sql,files,targets,owner.parent/'.r2-inspection')
                publish(root/'observer-error.json',{'fault':hits[0],'type':type(exc).__name__})
            finally:
                try: audit.close()
                finally:
                    closure['audit_closed']=audit._file.closed and not audit.failed
                    publication['closure_sample_at']=time.monotonic()
                    if closure.get('closed') is True and closure['audit_closed'] is True:
                        timing['observer_closed']=publication['closure_sample_at']
                    publish(root/'observer-inspections.json',{'events':inspection_events,'sql':sql,'files':files,'closure':closure,'timing':timing,'final_readback_sha256':publication['final_readback_sha256'],'publication':publication})
            if completed:
                h.issue_eligibility(m,timing)
                on_time=time.monotonic()<=limit
                publish(root/'eligibility-report.json',{'operation_id':m['id'],'receipt_sha256':sha(h.path(m['id'],'eligible')),'readback_in_time':on_time})
                assert on_time and time.monotonic()<=limit,'eligibility_reporting_deadline'
            if observer_fault=='summary_raise':
                try:
                    def summary_step(name):
                        if name=='write': raise OSError('summary_raise')
                    publish(root/'operator-summary.json',{'operation_id':m['id'],'outcome':'committed'},step=summary_step)
                except OSError: publish(root/'summary-error.json',{'fault':'summary_raise'})
            if observer_fault is not None:
                final=h.path(m['id'],'observed'); temporary=final.with_name(final.name+'.tmp')
                if observer_fault in ('summary_raise','observation_renamed','observation_final_readback'):
                    assert final.is_file() and not temporary.exists(); h.joined(m)
                else:
                    assert not final.exists() and temporary.is_file() and not h.path(m['id'],'eligible').exists()
                    raw=temporary.read_bytes(); assert raw
                    if observer_fault=='observation_short':
                        try: json.loads(raw)
                        except ValueError: pass
                        else: raise AssertionError('short_write_not_observed')
                    else: assert encoded(json.loads(raw))==raw
        elif not job['fault'] and job['command']['action'] in ('initialize','bind','backup','restore','mutate') and 'result' in rep and rep.get('operation_id') and not rep['result'].get('audit_unresolved') and observer_fault is None:
            raise AssertionError('missing_completion_evidence')
        elif observer_fault=='observer_absent':
            assert (root/'owner-closed.json').is_file(); publish(root/'observer-error.json',{'fault':'observer_absent'})
        rep['root']=root; return rep

    def run(self,f,action,**kw):
        observer_fault=kw.pop('observer_fault',None); force=kw.pop('force',None)
        return self.finish(self.launch(f,action,**kw),observer_fault=observer_fault,force=force)

    def config(self,f,config,name):
        path=Path(f['base'])/name; publish(path,config); f.update(config=str(path),pin=sha(path))

    def make(self,kind,*,name='primary'):
        base=self.base/name; base.mkdir(); docs=base/'documents'; docs.mkdir(); target=self.parent/(name+'-live')/'business.sqlite3'; profile=self.id+'-'+name
        for n,data in CORPUS.items(): (docs/n).write_bytes(data)
        f={'base':str(base),'state':str(self.state),'parent':str(self.parent),'docs':str(docs),'target':str(target),'profile':profile,'actor':ACTOR,'names':list(CORPUS),'policy':policies()}
        self.config(f,{'profile':profile,'actor':ACTOR,'destination':str(target),'operation':'initialize','rules':[rule('memory.write',target,'initialize')],'state_root':str(self.state),'allowed_parent':str(self.parent)},'provision.json')
        init=self.run(f,'initialize'); receipt=init['result']; assert receipt['outcome']=='unbound'; f['collection_id']=receipt['collection_id']; assert (self.state/'ownership'/f"w2c-{receipt['operation_id']}-observed.json").exists()
        en=self.run(f,'enroll',receipt=receipt,audit_path=str(init['root']/'audit.jsonl')); self.config(f,en['result']['config'],'admin.json'); assert f['pin']==en['result']['pin']
        f['expected']={}
        if kind!='E': self.bind(f)
        if kind in ('A','AB','AD','K','T','H'): self.mutation(f,'import','acme.txt')
        if kind in ('AB','K','T','H'): self.mutation(f,'import','beacon.txt')
        if kind=='AD': self.mutation(f,'import','denied.txt')
        if kind in ('K','T'): self.backup(f,self.parent/(name+'-backup'))
        if kind=='T': self.restore(f,self.parent/(name+'-restored'))
        if kind=='H': self.mutation(f,'refresh','acme.txt')
        catalog(inspect_file(target),f['expected']); return f

    def bind(self,f,mode='synthetic',**kw):
        if mode=='human':
            assert self.id=='C05a' and self.serial==2 and not self.jobs,'manual_readiness_scope'
            print('\nC05a MANUAL APPROVAL NEXT. Prepare Window B now.',flush=True)
            print('No approval countdown is running. Type READY in Window A only when both windows are ready.',flush=True)
            if input('Operator readiness: ').strip()!='READY': raise RuntimeError('operator_not_ready')
            publish(self.base/'operator-readiness.json',{'case':self.id,'run_id':self.run_id,'command':'C05a-003-bind','ready_at':time.monotonic()})
            print('C05a starting. Review the request and copy the displayed submission command to Window B.',flush=True)
        r=self.run(f,'bind',approval_mode=mode,**kw)
        assert r.get('result',{}).get('outcome')=='committed' and not r['result']['audit_unresolved'],r.get('reason','binding_not_committed')
        if mode=='human':
            ready=read(self.base/'operator-readiness.json'); challenge=read(r['root']/'challenge.json'); runner=read(r['root']/'runner.json')
            assert ready['command']==r['root'].name and ready['run_id']==challenge['run_id'] and ready['ready_at']<=runner['start']<=challenge['opened'],'operator_readiness_binding'
        assert inspect_file(Path(f['target']))['metadata']['r2_authority'].startswith('bound:'); return r

    def mutation(self,f,op,name,**kw):
        revision=f['expected'].get(name,(None,0,False))[1]
        if op=='refresh': (Path(f['docs'])/name).write_bytes(REFRESH)
        r=self.run(f,'mutate',name=name,operation=op,revision=None if op=='import' else revision,**kw)
        if not kw:
            assert r['result']['outcome']=='committed' and not r['result']['audit_unresolved']
            raw=REFRESH if op=='refresh' else f['expected'][name][0] if op=='remove' else CORPUS[name]
            f['expected'][name]=(raw,revision+1,op!='remove'); catalog(inspect_file(Path(f['target'])),f['expected'])
        return r

    def backup(self,f,dest,**kw):
        r=self.run(f,'backup',destination=str(dest),**kw)
        if not kw:
            assert r['result']['outcome']=='committed' and not r['result']['audit_unresolved']; f['backup']=str(dest); f['backup_expected']=dict(f['expected']); assert json.loads((dest/'manifest.json').read_bytes())['database_sha256']==sha(dbpath(dest)); f['backup_hashes']={p.name:sha(p) for p in dest.iterdir()}
        return r

    def restore(self,f,dest,**kw):
        r=self.run(f,'restore',backup=f['backup'],destination=str(dest),**kw)
        if not kw:
            assert r['result']['outcome']=='committed' and not r['result']['audit_unresolved']; f['restored']=str(dest); f['restore_result']={'operation_id':r['result']['operation_id'],'root':str(r['root'])}; catalog(inspect_file(dbpath(dest)),f['backup_expected'])
        return r

    def query(self,f,wanted=None,question=ACME):
        r=self.run(f,'read',question=question)
        assert r['result']['status']==('ready' if wanted else 'empty')
        assert [item['id'] for item in r['result']['records']]==([wanted] if wanted else []) and 'DENIED_PB_CANARY' not in json.dumps(r['result'])
        return r

    def member_refusal(self,f,action,*,expected_target=None,**args):
        before={p.name:sha(p) for p in (self.state/'ownership').iterdir() if p.is_file() and not p.name.endswith('.owner')}
        r=self.run(f,action,**args)
        assert r.get('reason') in ('operation_unresolved','enrollment_refused','profile_mismatch'),r
        assert not any(e['event'] in ('sqlite_connect','db_open','protected_read','inspection_copy_created') for e in r['trace']),r
        assert before=={p.name:sha(p) for p in (self.state/'ownership').iterdir() if p.is_file() and not p.name.endswith('.owner')}
        assert 'result' not in r and not r.get('operation_id') and not (r['root']/'challenge.json').exists()
        if expected_target is not None: assert r['refusal_target']==str(expected_target)
        return r

    def blocked(self,f,*,manifest=None,checkpoint=None):
        if inspectable_unbound(f):
            r=self.member_refusal(f,'bind')
        else: r=self.member_refusal(f,'read',question=ACME)
        if checkpoint: assert r.get('refusal')==checkpoint or r.get('reason')==checkpoint,(r.get('refusal'),checkpoint)
        if manifest:
            # Independent healthy source for testing target admission, including
            # a destination that was never published.
            for index,member in enumerate(manifest['members']):
                path=Path(member['path'])
                if path==Path(f['target']): continue
                other=self.probe_sources[index]
                if not path.exists(): self.member_refusal(other,'backup',destination=str(path.parent),expected_target=path)
                elif path.parent==Path(f.get('backup','missing')) or (path.parent/'manifest.json').is_file():
                    self.member_refusal(other,'restore',backup=str(path.parent),destination=str(self.parent/('probe-new-'+member['key'][:8])),expected_target=path)
                else:
                    conf=dict(other); state=inspect_file(path); conf.update(target=str(path),collection_id=state['metadata']['r2_collection_id'])
                    self.config(conf,{'version':1,'actor':ACTOR,'collection_id':conf['collection_id'],'destination':str(path),'rules':[rule('memory.write',conf['collection_id'],'bind_policy')],'profile':conf['profile'],'state_root':str(self.state),'allowed_parent':str(self.parent)},'probe-admin.json')
                    self.member_refusal(conf,'read',question=ACME,expected_target=path)
                    if manifest['operation']=='restore':
                        self.refuse_restore_enrollment(f,manifest,path,conf)
        return r

    def refuse_restore_enrollment(self,f,manifest,target,conf):
        oid=manifest['id']; root=Path(manifest['startup']).parent
        receipt_path=self.state/'ownership'/f'{key(Path(manifest["primary"]))}-operation-{oid}-restore-receipt'
        # The actual retained receipt and observed process facts are used;
        # an unresolved result cannot be converted into a healthy observation.
        receipt=read(receipt_path)
        if type(receipt.get('operation_id')) is not str:
            retained=next(p for p in self.edits.iterdir() if p.name.endswith(receipt_path.name))
            receipt=read(retained)
        assert receipt['restored_path']==str(target)
        runner=read(root/'runner.json'); observation=self.state/'ownership'/f'w2c-{oid}-observed.json'
        observed={'operation_id':oid,'receipt_sha256':digest(encoded(receipt)),'audit_sha256':sha(root/'audit.jsonl'),
                  'source_path':receipt['source_path'],'backup_path':receipt['backup_path'],'restored_path':receipt['restored_path'],
                  'profile':manifest['profile'],'pid':runner['pid'],'exit':runner['exit'],'forced':runner['forced'],
                  'handle_closed':runner['handle_closed'],'capture_closed':runner['capture_closed'],
                  'cleanup_verified':read(root/'report.json')['cleanup_verified'],'exit_observed':runner['exit_observed'],
                  'closed_at':runner['closed_at'],'audit_unresolved':not observation.exists()}
        opath=self.base/('enroll-observation-'+target.parent.name+'.json'); publish(opath,observed)
        config={'operation':'enroll_restore','actor':ACTOR,'profile':manifest['profile'],'state_root':str(self.state),'allowed_parent':str(self.parent),
                'receipt':receipt,'audit_sha256':sha(root/'audit.jsonl'),'owner_observation_sha256':sha(opath),'rules':[rule('memory.write',target,'enroll_restore')]}
        conf=dict(conf,profile=manifest['profile']); self.config(conf,config,'probe-restore-enroll.json')
        denied=self.member_refusal(conf,'enroll_restore',receipt=receipt,audit_path=str(root/'audit.jsonl'),owner_observation_path=str(opath))
        assert denied.get('reason')=='enrollment_refused' and 'result' not in denied
        if observation.exists(): assert denied['refusal'] is not None, 'restore_enrollment_did_not_reach_history'

    def preserve_case(self):
        files={}
        roots=[self.base,*[p for p in OUT.iterdir() if p.is_dir() and p.name.startswith(self.id+'-') and p!=self.base]]
        for root in roots:
            for p in root.rglob('*'):
                if p.is_file() and not getattr(p.lstat(),'st_file_attributes',0)&1024:
                    files[str(p.relative_to(OUT))]=sha(p)
        publish(OUT/(self.id+'-evidence.json'),{'id':self.id,'files':files})

    def manifest(self,oid): return read(self.state/'ownership'/f'w2c-{oid}-manifest.json')

    def tested_effect(self,f,r,row,before):
        oid=r['operation_id']; target=Path(f['target']); after=inspect_file(target)
        assert after['pending']==([oid] if row['pending'] else [])
        if 'binding' in row:
            assert (after['metadata']['r2_authority']!='unbound')==bool(row['binding'])
            assert logical(before)==logical(after)
            assert {k:v for k,v in before['metadata'].items() if k!='r2_authority'}=={k:v for k,v in after['metadata'].items() if k!='r2_authority'}
            trace=r['trace']; commits=[x for x in trace if x['event']=='bind_commit']; attempts=[x for x in trace if x['event']=='bind_commit_attempt']
            assert len(commits)==row['binding'] and len(attempts)==(1 if row['binding'] or row['fault']=='marker_abort' else 0)
            c=read(r['root']/'challenge.json'); decision=read(r['root']/'decision.json'); consumed=read(r['root']/'consumed.json'); review=read(r['root']/'review-terminal.json')
            assert decision['challenge']==c and consumed['outcome']==review['outcome']=='approved' and consumed['decision_sha256']==review['decision_sha256']==digest(encoded(decision))
            if row['binding']: assert after['metadata']['r2_authority']==c['review']['scope']['binding']
        else:
            op=row['action']; committed=bool(row['mutation']); expected=dict(f['expected'])
            if committed and op in ('import','refresh','remove'):
                n='beacon.txt' if op=='remove' else 'acme.txt'; raw=REFRESH if op=='refresh' else CORPUS[n]
                expected[n]=(raw,expected.get(n,(None,0,False))[1]+1,op!='remove')
            catalog(after,expected)
            assert after['metadata']==before['metadata']
            if op in ('backup','restore'):
                dest=self.parent/'tested-publication'; assert dbpath(dest).exists()==committed
                assert len([x for x in r['trace'] if x['event']=='publication_attempt'])==int(committed)
                if committed:
                    published=inspect_file(dbpath(dest)); catalog(published,f['backup_expected'] if op=='restore' else f['expected'])
                    assert published['metadata']['r2_authority']=='unbound' and not published['pending']
                    if op=='restore': assert published['metadata']['r2_collection_id'] not in (before['metadata']['r2_collection_id'],inspect_file(dbpath(f['backup']))['metadata']['r2_collection_id'])
                    else: assert json.loads((dest/'manifest.json').read_bytes())['database_sha256']==sha(dbpath(dest))
                if op=='restore': assert {p.name:sha(p) for p in Path(f['backup']).iterdir()}==f['backup_hashes']
            else:
                assert len([x for x in r['trace'] if x['event']=='mutation_commit'])==int(committed)
        assert not (self.state/'ownership'/f'w2c-{oid}-observed.json').exists() or row['check']=='eligible'
        assert (self.state/'ownership'/f'w2c-{oid}-eligible.json').exists()==(row['check']=='eligible')
        records=[x for x in map(json.loads,(r['root']/'audit.jsonl').read_bytes().splitlines()) if x.get('idempotency_key')==oid and x['event_type'].startswith('r2.memory.')]
        terminal=[x for x in records if x['event_type']=='r2.memory.terminal']
        if row['fault'] in ('terminal_raise','intent_drop','intent_raise'): assert not terminal
        if row['fault'] in ('receipt_create','receipt_read','ack_abort','ack_readback','terminal_read_raise','report_before_ack'): assert len(terminal)==1 and terminal[0]['decision']=='committed'
        base=self.state/'ownership'; manifest=self.manifest(oid)
        if row['fault'] in ('close_2','close_drop_3'):
            expected_closes=1 if row['fault']=='close_2' else 2
            assert len(list(base.glob('*-operation-'+oid+'-closed.json')))==expected_closes
            assert len(list(base.glob('*-operation-'+oid+'-started.json')))==len(manifest['members'])
        if row['fault']=='start_2': assert len(list(base.glob('*-operation-'+oid+'-started.json')))==1 and not records
        if row['fault']=='ack_readback': assert not (base/f'w2c-{oid}-ack.json').exists()
        if row['fault']=='decision_duplicate': assert len([x for x in records if x['event_type']=='r2.memory.decision'])==2
        if row['fault']=='decision_foreign': assert len([x for x in records if x['event_type']=='r2.memory.decision' and x['actor_id']=='foreign-actor'])==1
        if row['fault'] in ('intent_drop','intent_raise'): assert not records
        publish(r['root']/'independent-effect.json',{'before':before,'after':after,'operation_id':oid,'B':row.get('binding',0),'M':row.get('mutation',0)})
        return after

    def corruption(self,f,row):
        h=self.state/'ownership'; target=Path(f['target']); k=key(target); tip=h/f'w2c-target-{k}-tip.json'; oid=read(tip)['id']
        if row['fault'] in ('binding_receipt_missing','binding_receipt_invalid'):
            oid=next(read(p)['id'] for p in h.glob('w2c-*-manifest.json') if read(p)['operation']=='bind' and read(p)['primary']==str(target))
        if row['fault'] in ('restore_receipt_invalid','set_incomplete','backup_close_missing'): oid=f['restore_result']['operation_id']
        m=self.manifest(oid); mf=h/f'w2c-{oid}-manifest.json'; obs=h/f'w2c-{oid}-observed.json'; audit=Path(m['audit']); start=h/f'{k}-operation-{oid}-started.json'; close=h/f'{k}-operation-{oid}-closed.json'; origin=h/f'w2c-target-{k}-origin.json'
        def remove(path): path.rename(self.edits/(str(len(list(self.edits.iterdir())))+'-'+path.name))
        def rewrite(path,data): remove(path); path.write_bytes(data)
        def obj(path,fn): value=read(path); fn(value); rewrite(path,encoded(value))
        edit=row['fault']
        if edit in ('start_missing','close_missing','observation_missing','origin_missing','tip_missing'): remove({'start_missing':start,'close_missing':close,'observation_missing':obs,'origin_missing':origin,'tip_missing':tip}[edit])
        elif edit in ('start_invalid','close_invalid','observation_invalid'): rewrite({'start_invalid':start,'close_invalid':close,'observation_invalid':obs}[edit],b'{')
        elif edit in ('terminal_missing','terminal_invalid','terminal_duplicate'):
            lines=audit.read_bytes().splitlines(); terminal=next(x for x in lines if json.loads(x).get('event_type')=='r2.memory.terminal'); values=[x for x in lines if x!=terminal] if edit=='terminal_missing' else [b'{' if x==terminal else x for x in lines] if edit=='terminal_invalid' else lines+[terminal]; rewrite(audit,b'\n'.join(values)+b'\n')
        elif edit.startswith('binding_receipt_'):
            p=h/f'{k}-operation-{oid}-receipt'
            if edit.endswith('missing'): remove(p)
            else: rewrite(p,b'{')
        elif edit=='restore_receipt_invalid': obj(h/f'{key(Path(m["primary"]))}-operation-{oid}-restore-receipt',lambda v:v.update(operation_id=1))
        elif edit=='history_missing':
            for p in list(h.iterdir()):
                if not p.name.endswith('.owner'): remove(p)
        elif edit=='physical_mismatch':
            (self.edits/'physical-before.sqlite3').write_bytes(target.read_bytes())
            with closing(sqlite3.connect(target)) as db:
                with db: db.execute("UPDATE memory_metadata SET value='unbound' WHERE key='r2_authority'")
        elif edit=='operation_foreign': obj(close,lambda v:v['identity'].update(operation_id='f'*32))
        elif edit in ('actor_foreign','config_foreign','collection_foreign','command_foreign','policy_foreign','audit_foreign','audit_outside'):
            field={'actor_foreign':'actor','config_foreign':'config_sha256','collection_foreign':'collection_id','command_foreign':'command_sha256','policy_foreign':'policy_sha256','audit_foreign':'audit','audit_outside':'audit'}[edit]
            value='foreign-actor' if edit=='actor_foreign' else 'f'*32 if edit=='collection_foreign' else str(next(p for p in OUT.glob(self.id+'-*/audit.jsonl') if p!=audit)) if edit=='audit_foreign' else str(ROOT/'AGENTS.md') if edit=='audit_outside' else 'f'*64
            obj(mf,lambda v:v.update({field:value})); obj(tip,lambda v:v.update(sha256=sha(mf)))
        elif edit=='set_incomplete': obj(obs,lambda v:v['states'].pop(key(dbpath(f['backup']))))
        elif edit=='backup_close_missing': remove(h/f'{key(dbpath(f["backup"]))}-operation-{oid}-closed.json')
        elif edit=='predecessor_missing':
            prior=next(x['previous'] for x in m['members'] if x['key']==k); remove(h/f'w2c-{prior["id"]}-manifest.json')
        elif edit=='tip_old': obj(tip,lambda v:v.update(next(x['previous'] for x in m['members'] if x['key']==k)))
        elif edit=='fork':
            clone=dict(m,id='f'*32); publish(h/f'w2c-{clone["id"]}-manifest.json',clone)
        elif edit=='namespace_foreign':
            other=self.base/'foreign-state'; (other/'ownership').mkdir(parents=True); f['state']=str(other)
        else: raise AssertionError(edit)
        self.blocked(f,manifest=m if len(m['members'])>1 else None,checkpoint=row['checkpoint'])

    def inspection(self,f,row):
        mode=row['fault']; before=inspect_file(Path(f['target']))
        if f['expected']=={}: fault=self.run(f,'bind',approval_mode='synthetic',fault='intent_drop')
        elif mode=='missing_member': fault=self.restore(f,self.parent/'tested-publication',fault='terminal_raise')
        elif mode=='busy':
            (Path(f['docs'])/'acme.txt').write_bytes(REFRESH)
            job=self.launch(f,'mutate',name='acme.txt',operation='refresh',revision=1,fault='kill_after'); end=time.monotonic()+15
            while not (job['root']/'barrier.json').exists():
                assert job['p'].poll() is None and time.monotonic()<end; time.sleep(.02)
            barrier=read(job['root']/'barrier.json'); assert barrier['pid']==job['p'].pid and barrier['state']['pending']==[barrier['operation_id']] and job['p'].poll() is None
            fault={'operation_id':barrier['operation_id']}
        else: fault=self.mutation(f,'refresh','acme.txt',fault='terminal_raise')
        m=self.manifest(fault['operation_id']); targets=[x['path'] for x in m['members']]; rules=[rule('memory.read',p,'reconcile') for p in targets]
        if mode=='no_grant': rules=[rule('memory.write','collection','verify')]
        if mode=='missing_member': rules=[r for r in rules if r['target']!=str(dbpath(f['backup']))]
        expected=None; previous=None
        if mode=='committed':
            after=inspect_file(Path(f['target'])); catalog(after,{**f['expected'],'acme.txt':(REFRESH,2,True)})
            assert after['pending']==[m['id']]; expected={str(f['target']):evidence_state(after)}
        if mode=='unchanged': previous={str(f['target']):evidence_state(before)}
        if mode in ('wal','shm','journal'): Path(f['target']+'-'+mode).write_bytes(b'W2-C synthetic retained sidecar')
        physical_before={p:sha(Path(p)) for p in targets if Path(p).is_file()} if mode!='busy' else {}
        sidecar_before={p:sidecars(Path(p)) for p in targets} if mode!='busy' else {}
        scope={'id':m['id'],'targets':targets,'rules':rules,'expected':expected,'before':previous}
        journal_before={p.name:sha(p) for p in (self.state/'ownership').iterdir() if p.is_file() and not p.name.endswith('.owner')}
        r=self.run(f,'reconcile',inspection=scope,operation_id='f'*32 if mode=='wrong_id' else m['id'],fault=mode if mode in ('inspection_audit','inspection_read') else None)
        wanted=row['expected']
        if wanted in ('committed','unchanged'): assert r['result']['effect']==wanted and r['result']['completion']=='unresolved'
        elif mode in ('wal','shm','journal','inspection_read'): assert r['result']['reason']==wanted and r['result']['effect']=='unknown'
        else: assert r['reason']==wanted and not any(x['event'] in ('sqlite_connect','inspection_copy_created') for x in r['trace'])
        assert 'DENIED_PB_CANARY' not in json.dumps(r.get('result',{}))
        assert journal_before=={p.name:sha(p) for p in (self.state/'ownership').iterdir() if p.is_file() and not p.name.endswith('.owner')}
        if mode!='busy':
            assert all(sha(Path(p))==h for p,h in physical_before.items()) and all(sidecars(Path(p))==h for p,h in sidecar_before.items())
        if mode in ('wal','shm','journal'): assert not any(x['event'] in ('sqlite_connect','inspection_copy_created') for x in r['trace'])
        if mode=='inspection_read':
            assert sum(x['event']=='db_open' for x in r['trace'])==sum(x['event']=='db_close' for x in r['trace'])==1
        if mode=='busy':
            publish(job['root']/'release.json',{'release':True}); self.finish(job)
        self.blocked(f,manifest=m if len(m['members'])>1 else None)

    def workflow(self,f,row):
        name=row['check']
        if name=='healthy_binding':
            bound=self.bind(f,'human'); self.query(f); self.mutation(f,'import','acme.txt'); self.query(f,rid('acme.txt',CORPUS['acme.txt']))
            expires=time.monotonic()+90; old=self.run(f,'proof',question=ACME,session='proof',turn='proof',expires=expires)['result']; verified=self.run(f,'check_proof',question=ACME,session='proof',turn='proof',proof=old); assert verified['result']=={'status':'verified'} and time.monotonic()<expires
            self.mutation(f,'refresh','acme.txt'); assert time.monotonic()<expires; stale=self.run(f,'check_proof',question=ACME,session='proof',turn='proof',proof=old); assert stale['reason']=='proof_mismatch' and time.monotonic()<expires
            self.query(f,rid('acme.txt',REFRESH)); self.mutation(f,'remove','acme.txt'); self.query(f)
            challenge=bound['root']/'challenge.json'
            try: approval.submit(challenge,read(challenge)['nonce'],run_root=OUT)
            except ValueError: pass
            else: raise AssertionError('approval replay accepted')
        elif name=='healthy_restore':
            backup_dest=self.parent/'workflow-backup'; self.backup(f,backup_dest); bsha=sha(dbpath(backup_dest)); self.mutation(f,'refresh','acme.txt'); self.restore(f,self.parent/'workflow-restored'); assert sha(dbpath(backup_dest))==bsha
            self.query(f,rid('acme.txt',REFRESH)); self.enroll_restored(f)
            # A subsequent valid source change must not invalidate historical
            # completion evidence of the independently bound restored target.
            self.query(f,rid('acme.txt',REFRESH))
        elif name=='healthy_reconcile':
            tip=read(self.state/'ownership'/f'w2c-target-{key(Path(f["target"]))}-tip.json'); m=self.manifest(tip['id']); target=f['target']; state=evidence_state(inspect_file(Path(target))); scope={'id':m['id'],'targets':[target],'rules':[rule('memory.read',target,'reconcile')],'expected':{target:state},'before':None}
            initial=sha(Path(target)); journal={p.name:sha(p) for p in (self.state/'ownership').iterdir() if not p.name.endswith('.owner')}
            r=self.run(f,'reconcile',operation_id=m['id'],inspection=scope); assert r['result']['completion']=='complete' and 'DENIED_PB_CANARY' not in json.dumps(r['result']); self.query(f,rid('acme.txt',CORPUS['acme.txt'])); r=self.run(f,'mutate',name='acme.txt',operation='import',revision=None); assert r['result']['outcome']=='unchanged' and not r['operation_id']
            assert sha(Path(target))==initial and not sidecars(Path(target)) and journal=={p.name:sha(p) for p in (self.state/'ownership').iterdir() if not p.name.endswith('.owner')}
        elif name=='healthy_unchanged':
            before=inspect_file(Path(f['target'])); r=self.mutation(f,'refresh','acme.txt',fault='mutation_abort'); assert (self.state/'ownership'/f'w2c-{r["operation_id"]}-observed.json').exists(); assert inspect_file(Path(f['target']))==before; self.query(f,rid('acme.txt',CORPUS['acme.txt']))
        elif name=='healthy_other_profile':
            self.mutation(f,'refresh','acme.txt'); alternate=dict(f,profile=f['profile']+'-other'); config=read(Path(f['config'])); config['profile']=alternate['profile']; self.config(alternate,config,'other-profile.json'); self.query(alternate,rid('acme.txt',REFRESH))
            # A valid final observation must not independently authorize a restart.
            target=Path(f['target']); oid=read(self.state/'ownership'/f'w2c-target-{key(target)}-tip.json')['id']
            observation=self.state/'ownership'/f'w2c-{oid}-observed.json'; eligible=self.state/'ownership'/f'w2c-{oid}-eligible.json'
            before=sha(observation); database=sha(target); receipt_hash=sha(eligible)
            retained=self.edits/eligible.name; eligible.rename(retained)
            denied=self.member_refusal(alternate,'read',question=ACME,expected_target=target)
            assert denied['refusal']=='missing_eligible' and not eligible.exists() and sha(retained)==receipt_hash and sha(observation)==before and sha(target)==database,'missing_eligible_restart'
            assert not any(e['event']=='original_file_access' for e in denied['trace']),'missing_eligible_original_access'
        else: raise AssertionError(name)

    def enroll_restored(self,f):
        oid=f['restore_result']['operation_id']; root=Path(f['restore_result']['root']); m=self.manifest(oid); receipt=read(self.state/'ownership'/f'{key(Path(f["target"]))}-operation-{oid}-restore-receipt'); runner=read(root/'runner.json'); restored=Path(receipt['restored_path']); observed={'operation_id':oid,'receipt_sha256':digest(encoded(receipt)),'audit_sha256':sha(root/'audit.jsonl'),'source_path':receipt['source_path'],'backup_path':receipt['backup_path'],'restored_path':receipt['restored_path'],'profile':m['profile'],'pid':runner['pid'],'exit':runner['exit'],'forced':runner['forced'],'handle_closed':runner['handle_closed'],'capture_closed':runner['capture_closed'],'cleanup_verified':True,'exit_observed':runner['exit_observed'],'closed_at':runner['closed_at'],'audit_unresolved':False}
        opath=root/'restore-observed.json'; publish(opath,observed)
        rf=dict(f,target=str(restored),collection_id=receipt['restored_id'],expected=f['backup_expected']); config={'operation':'enroll_restore','actor':ACTOR,'profile':m['profile'],'state_root':str(self.state),'allowed_parent':str(self.parent),'receipt':receipt,'audit_sha256':sha(root/'audit.jsonl'),'owner_observation_sha256':sha(opath),'rules':[rule('memory.write',restored,'enroll_restore')]}
        self.config(rf,config,'restore-enroll.json'); rep=self.run(rf,'enroll_restore',receipt=receipt,audit_path=str(root/'audit.jsonl'),owner_observation_path=str(opath)); self.config(rf,rep['result']['config'],'restored-admin.json')
        prebind=self.run(rf,'read',question=ACME); assert prebind['reason']=='collection_not_ready' and not any(e['event']=='protected_read' for e in prebind['trace'])
        stale=dict(rf,config=f['config'],pin=f['pin'],collection_id=f['collection_id']); stale['target']=str(restored)
        # Use the supported old grant attempt: old collection identity on a
        # valid independently pinned new destination, not a corrupt config.
        old_cfg=read(Path(f['config'])); old_cfg['destination']=str(restored)
        self.config(stale,old_cfg,'stale-restore-admin.json'); refused=self.run(stale,'read',question=ACME)
        assert refused['reason']=='scope_mismatch' and not any(e['event']=='protected_read' for e in refused['trace'])
        self.bind(rf); self.query(rf,rid('acme.txt',CORPUS['acme.txt'])); self.query(rf,rid('beacon.txt',CORPUS['beacon.txt']),BEACON)

    def execute(self):
        row=self.row; f=self.make(row['fixture']); action=row['action']; fault=row['fault']
        if row.get('unrelated') or action in ('backup','restore') or f.get('restored') or row.get('fault')=='missing_member':
            self.probe_sources={}
            for n in range(3):
                other=self.make('AB',name='probe-'+str(n)); self.probe_sources[n]=other
        if action=='corrupt': return self.corruption(f,row)
        if action=='workflow': return self.workflow(f,row)
        if action=='inspection': return self.inspection(f,row)
        before=inspect_file(Path(f['target']))
        observer_fault=fault if fault.startswith('observation_') or fault in ('observer_absent','summary_raise') else None
        host_fault=None if observer_fault else fault
        force=fault if row['check']=='forced' else None
        extras={'fault':host_fault,'observer_fault':observer_fault,'force':force}
        if action=='bind': r=self.run(f,'bind',approval_mode='synthetic',**extras)
        elif action in ('import','refresh','remove'):
            name='beacon.txt' if action=='remove' else 'acme.txt'; r=self.mutation(f,action,name,**extras)
        elif action=='backup': r=self.backup(f,self.parent/'tested-publication',**extras)
        else: r=self.restore(f,self.parent/'tested-publication',**extras)
        if force:
            wal=Path(f['target']+'-wal'); before_wal=sha(wal); self.blocked(f); assert sha(wal)==before_wal
            barrier=read(r['root']/'barrier.json')
            if force=='kill_before': assert barrier['state']['logical']==digest(encoded(logical(before)))
            else:
                # The retained commit witness is independent of the now
                # inaccessible post-exit WAL snapshot.
                observed=barrier['catalog']; state={'sources':{x['source_id']:x for x in observed['sources']},'records':{x['id']:x for x in observed['records']},'fts':observed['fts'],'integrity':barrier['state']['integrity']}
                catalog(state,{**f['expected'],'acme.txt':(REFRESH,2,True)})
                assert barrier['state']['logical']==digest(encoded(observed)) and barrier['state']['authority']==before['metadata']['r2_authority']
            scope={'id':r['operation_id'],'targets':[f['target']],'rules':[rule('memory.read',f['target'],'reconcile')],'expected':None,'before':None}
            recon=self.run(f,'reconcile',operation_id=r['operation_id'],inspection=scope)
            assert {k:recon['result'][k] for k in ('effect','completion','reason')}=={'effect':'unknown','completion':'unresolved','reason':'sidecar_unresolved'} and recon['result']['sidecars'][f['target']]['-wal']==before_wal and not any(e['event']=='sqlite_connect' for e in recon['trace']); assert sha(wal)==before_wal
            return
        if fault=='manifest_short':
            assert not r.get('operation_id'); assert not (self.parent/'tested-publication').exists()
            assert inspect_file(Path(f['target']))==before
            self.blocked(f); self.blocked(self.probe_sources[0]); return
        self.tested_effect(f,r,row,before)
        if fault=='intent_drop' or fault=='intent_raise': assert r.get('reason')=='audit_pre_effect_failed'
        if fault=='pending_abort': assert r.get('reason')=='pending_failed'
        if fault=='cancel_before_marker': assert r.get('reason')=='cancelled'
        if fault=='expire_before_marker': assert r.get('reason')=='approval_expired'
        m=self.manifest(r['operation_id'])
        if row['check']=='plausible_close':
            h=self.state/'ownership'; oid=m['id']; k=key(Path(f['target'])); terminal=next(e for e in map(json.loads,Path(m['audit']).read_bytes().splitlines()) if e['event_type']=='r2.memory.terminal'); start=read(h/f'{k}-operation-{oid}-started.json'); publish(h/f'{k}-operation-{oid}-closed.json',dict(start,phase='closed',terminal_sha256=digest(encoded(terminal))))
        if row['check']=='eligible': self.query(f,rid('acme.txt',REFRESH))
        else: self.blocked(f,manifest=m if len(m['members'])>1 else None)
        if row.get('unrelated')=='eligible': self.query(self.probe_sources[0],rid('acme.txt',CORPUS['acme.txt']))

    def cleanup(self):
        for job in self.jobs[:]:
            p=job['p']
            if p.poll() is None: p.kill(); p.wait(timeout=10)
            handle=release_process_handle(p); job['out'].close(); job['err'].close(); publish(job['root']/'aborted.json',{'pid':p.pid,'exit':p.returncode,'handle_closed':handle}); self.jobs.remove(job)


def inspectable_unbound(f):
    path=Path(f['target'])
    if sidecars(path): return False
    return inspect_file(path)['metadata']['r2_authority']=='unbound'


def main():
    if not __debug__ or sys.argv[1:]!=['--execute-reviewed'] or not APPROVAL.exists(): raise SystemExit('W2-C execution not authorized')
    from check_r2_w2c_readonly import runtime, OUT as QUAL_OUT, validate_qualification
    provenance=runtime()
    from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
    pin=sha(FREEZE); assert read(APPROVAL)=={'approved':True,'source_freeze_sha256':pin}
    freeze=pinned_json(FREEZE,pin)
    assert freeze['mapping_count']==20 and freeze['accepted_prefix_count']==74 and freeze['standalone_count']==3 and freeze['accepted_standalone_count']==6
    verify_inventory(ROOT,freeze['files'],count=freeze['file_count'])
    archive=ROOT/'.codex-build/r2-w2c-continuation-before-protocol-correction'
    prior=pinned_json(archive/'docs/architecture/maya_r2_w2c_continuation_source_freeze.json','681ccdf96d6c6a710201f664351373b1d1823533a39801bffe200f492ed5a22b')
    verify_inventory(archive,prior['files'],count=141)
    assert all(sha(ROOT/p)==h for p,h in prior['files'].items() if p not in ('scripts/check_r2_w2c.py','scripts/r2_w1_approval_file.py')),'qualified_source_changed'
    remaining=CASES[74:]; remaining_ids=IDS[74:]
    assert len(remaining)==20 and remaining_ids[0]=='C05a' and remaining_ids[-1]=='C06o' and json.loads(MAP.read_bytes())['cases']==remaining
    from r2_w2c_continuation_history import DATA_SHA, OLD_SHA
    continuation_pin='57009951f2b832c4259f306828d798a85e62d52966aa6566b0dfb76dfbb3afc6'
    pinned_json(QUAL_OUT/'results.json',continuation_pin)
    validate_qualification(provenance)
    from r2_w2c_gate_prefix import verify_prefix
    prefix=verify_prefix()
    accepted=verify_prior(); OUT.mkdir(); run_id=uuid4().hex
    interactive=[]
    lengths={'E':2,'B':3,'A':4,'AB':5,'AD':5,'K':6,'T':7,'H':6}
    for row in remaining:
        cid=row['id']; count=lengths[row['fixture']]
        if row['fixture']!='E': interactive.append(f'{cid}-003-bind')
        if row.get('unrelated') or row['action'] in ('backup','restore') or row['fixture']=='T' or row.get('fault')=='missing_member':
            for _ in range(3): interactive.append(f'{cid}-{count+3:03}-bind'); count+=5
        if row['action']=='bind' or row['id'] in ('C05a','C06f'): interactive.append(f'{cid}-{count+1:03}-bind')
        if row['id']=='C05b': interactive.append(f'{cid}-{count+8:03}-bind')
    publish(OUT/'freeze.json',{'revision':'W2-C','run_id':run_id,'interactive':interactive,'q01':accepted,'pure_data_sha256':DATA_SHA,'accepted_standalone_sha256':OLD_SHA,'continuation_sha256':continuation_pin,'accepted_prefix':prefix,'sources':{str(ROOT/p):h for p,h in freeze['files'].items()}})
    passed=[]; failure=None
    for row in remaining:
        case=CaseRun(row,run_id)
        try:
            print(row['id']+' START',flush=True)
            case.execute(); verify_prior(); passed.append(row['id']); print(row['id']+' PASS',flush=True)
        except Exception as exc:
            failure={'case':row['id'],'reason':str(exc),'type':type(exc).__name__}; print(failure,flush=True); break
        finally: case.cleanup(); case.preserve_case()
    verify_prior()
    assert verify_prefix()==prefix,'prefix_changed'
    integrity=all(sha(ROOT/p)==h for p,h in freeze['files'].items())
    for evidence in OUT.glob('*-evidence.json'):
        integrity=integrity and all(sha(OUT/p)==h for p,h in read(evidence)['files'].items())
    publish(OUT/'results.json',{'complete':len(passed)==20 and integrity,'integrity_verified':integrity,'accepted_prefix':prefix,'passed':passed if integrity else [],'observed_passes':passed,'not_passed':[i for i in remaining_ids if i not in passed or not integrity],'consolidated_passed':prefix['accepted_ids']+passed if integrity else [],'failure':failure})
    return 0 if len(passed)==20 and integrity else 1


from r2_w2c_completion_history import verify_prior

if __name__=='__main__': raise SystemExit(main())
