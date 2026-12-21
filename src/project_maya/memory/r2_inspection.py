"""Verified disposable reads of closed SQLite files under existing owner locks."""
from contextlib import contextmanager
import hashlib
import json
import os
import re
import sqlite3
import stat
import time
import math
import ctypes
from ctypes import wintypes

from ..governance import ActionDeniedError
from .r2_store import canonical
from .r2_inspection_acl import equivalent_boundary


SUFFIXES = ('-wal', '-shm', '-journal')


def require(ok, reason):
    if not ok:
        raise ActionDeniedError(reason)


def identity(path):
    info = canonical(path).stat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_ino != 0,
            'inspection_file_identity')
    return [info.st_dev, info.st_ino]


def fingerprint(path, deadline=None):
    path = canonical(path)
    before = identity(path)
    h = hashlib.sha256(); size = 0
    with path.open('rb') as stream:
        while block := stream.read(1024 * 1024):
            if deadline is not None: require(time.monotonic()<deadline,'inspection_deadline')
            h.update(block); size += len(block)
    require(identity(path) == before and path.stat().st_size == size, 'inspection_changed')
    return {'identity':before, 'bytes':size, 'sha256':h.hexdigest()}


def inventory(path, deadline=None):
    path = canonical(path)
    files = {}
    for suffix in ('', *SUFFIXES):
        member = canonical(path.with_name(path.name + suffix))
        try: member.lstat()
        except FileNotFoundError: continue
        files[suffix] = fingerprint(member,deadline)
    return files


def verify_closed(path):
    # Windows exclusive open detects an outstanding incompatible DB handle.
    # Cooperating owners cannot reopen between this probe and copying.
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = (wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,
                       wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle; close.argtypes=(wintypes.HANDLE,); close.restype=wintypes.BOOL
    name=str(canonical(path))
    name='\\\\?\\UNC\\'+name[2:] if name.startswith('\\\\') else '\\\\?\\'+name
    handle = create(name,0x80000000,0,None,3,0x80,None)
    require(handle not in (None,ctypes.c_void_p(-1).value),'inspection_original_open')
    require(close(handle),'inspection_original_open')


def scratch_root(owner):
    return canonical(owner.parent / '.r2-inspection')


def check_residue(owner, keys):
    root = scratch_root(owner)
    if not root.exists(): return
    require(root.is_dir(), 'inspection_cleanup_unresolved')
    for entry in root.iterdir():
        canonical(entry)
        require(entry.is_dir() and re.fullmatch('[0-9a-f]{64}',entry.name), 'inspection_cleanup_unresolved')
        try: members = json.loads(canonical(entry/'members.json').read_bytes())
        except (OSError,ValueError) as exc: raise ActionDeniedError('inspection_cleanup_unresolved') from exc
        require(type(members) is list and 1 <= len(members) <= 3 and all(type(k) is str for k in members)
                and members == sorted(set(members))
                and all(re.fullmatch('[0-9a-f]{64}', k) for k in members),
                'inspection_cleanup_unresolved')
        require(entry.name == hashlib.sha256('-'.join(members).encode()).hexdigest(), 'inspection_cleanup_unresolved')
        require(not set(keys).intersection(members), 'inspection_cleanup_unresolved')


def deadline_for(owner):
    deadline=owner.inspection_deadline
    require(type(deadline) in (float,int) and math.isfinite(deadline) and time.monotonic()<deadline,'inspection_deadline')
    return deadline


def baseline(owner, targets):
    targets = tuple(canonical(p) for p in targets)
    require(bool(targets) and len(set(targets)) == len(targets), 'scope_mismatch')
    for path in targets:
        owner.require(path)
        require(not any(s.path == path and s._connection is not None for s in owner._stores),
                'inspection_original_open')
    check_residue(owner,[owner.require(p) for p in targets])
    deadline=deadline_for(owner)
    for path in targets:
        try: path.lstat()
        except FileNotFoundError: continue
        verify_closed(path)
    states = {path:inventory(path,deadline) for path in targets}
    require(not any(set(v) - {''} for v in states.values()), 'sidecar_unresolved')
    return states


def unchanged(states, deadline=None):
    require(all(inventory(path,deadline) == old for path, old in states.items()), 'inspection_changed')


@contextmanager
def verified_copy(owner, target, *, states=None, step=lambda *_:None, observe=lambda *_:None):
    target = canonical(target); owner.require(target)
    deadline=deadline_for(owner)
    keys = sorted(k for k in owner._held if not k.startswith('profile-'))
    require(1 <= len(keys) <= 3, 'scope_mismatch')
    check_residue(owner, keys)
    states = baseline(owner, (target,)) if states is None else states
    for path in states: owner.require(path)
    require(target in states and '' in states[target], 'missing_effect_target')
    unchanged(states,deadline)
    verify_closed(target)
    observe('original_before', {str(p):v for p,v in states.items()})
    observe('original_exclusive_probe_closed',str(target))
    root = scratch_root(owner); root.mkdir(exist_ok=True); canonical(root)
    require(root.is_dir(),'inspection_cleanup_unresolved')
    root_acl=equivalent_boundary(owner.parent,root)
    root_stat=root.stat(); root_id=(root_stat.st_dev,root_stat.st_ino)
    # A missing or invalid membership record blocks the namespace rather than
    # losing a participant if creation is interrupted.
    stage = canonical(root / hashlib.sha256('-'.join(keys).encode()).hexdigest()); stage.mkdir()
    stage_stat=stage.stat(); stage_id=(stage_stat.st_dev,stage_stat.st_ino)
    stage_acl=equivalent_boundary(target.parent,stage)
    observe('inspection_directory_boundary',{'root':root_acl,'stage':stage_acl})
    membership = stage/'members.json'
    raw = json.dumps(keys,separators=(',',':')).encode()
    with membership.open('xb') as stream:
        require(stream.write(raw)==len(raw),'inspection_cleanup_unresolved')
        stream.flush(); os.fsync(stream.fileno())
    marker = fingerprint(membership)
    require(membership.read_bytes()==raw,'inspection_cleanup_unresolved')
    copy = stage / 'inspection.sqlite3'; copy_id = None; opened = False
    try:
        with copy.open('xb') as dst:
            copy_id = identity(copy)
            file_acl=equivalent_boundary(target,copy)
            observe('inspection_file_boundary',file_acl)
            with target.open('rb') as src:
                while block := src.read(1024 * 1024):
                    require(time.monotonic()<deadline,'inspection_deadline')
                    require(dst.write(block) == len(block), 'inspection_copy_mismatch')
        observe('copy_created', str(copy))
        step('copy_before_verify', copy)
        copied = fingerprint(copy,deadline); original = states[target]['']
        observe('copy_before_open', copied)
        require(copied['identity'] == copy_id and copy_id != original['identity'] and
                (copied['bytes'],copied['sha256']) == (original['bytes'],original['sha256']),
                'inspection_copy_mismatch')
        unchanged(states,deadline)
        require(fingerprint(copy,deadline) == copied and set(inventory(copy,deadline)) == {''}, 'inspection_copy_mismatch')
        require(equivalent_boundary(target,copy)==file_acl,'inspection_access_boundary')
        require(time.monotonic()<deadline,'inspection_deadline')
        opened = True
        try: yield copy
        finally:
            if not owner.unresolved:
                step('copy_after_close', copy)
                require(fingerprint(copy,deadline) == copied, 'inspection_copy_mismatch')
                unchanged(states,deadline)
    finally:
        # Connection close failure must mark the owner unresolved before
        # reaching this block; never delete files with a possibly live handle.
        if owner.unresolved:
            raise ActionDeniedError('inspection_cleanup_unresolved')
        try:
            remaining = inventory(copy)
            observe('copy_after_close', remaining)
            stage_stat=canonical(stage).stat()
            root_stat=canonical(root).stat()
            require((root_stat.st_dev,root_stat.st_ino)==root_id,'inspection_cleanup_unresolved')
            require((stage_stat.st_dev,stage_stat.st_ino)==stage_id, 'inspection_cleanup_unresolved')
            require(set(p.name for p in stage.iterdir()) == {copy.name+s for s in remaining}|{'members.json'},
                    'inspection_cleanup_unresolved')
            require(fingerprint(membership)==marker,'inspection_cleanup_unresolved')
            require(equivalent_boundary(owner.parent,root)==root_acl and equivalent_boundary(target.parent,stage)==stage_acl,'inspection_access_boundary')
            require(not (set(remaining)-{''}) or opened, 'inspection_cleanup_unresolved')
            for suffix, value in remaining.items():
                path = canonical(copy.with_name(copy.name+suffix))
                require(identity(path) == value['identity'] and (suffix != '' or copy_id == value['identity']),
                        'inspection_cleanup_unresolved')
                if suffix == '': step('copy_before_remove', copy)
                path.unlink(); observe('copy_removed', str(path))
            membership.unlink(); stage.rmdir(); require(not stage.exists(), 'inspection_cleanup_unresolved')
            observe('copy_cleanup', True)
        except Exception as exc:
            observe('copy_cleanup', False)
            raise ActionDeniedError('inspection_cleanup_unresolved') from exc
        observe('original_after', {str(p):inventory(p,deadline) for p in states})
        unchanged(states,deadline)
        require(time.monotonic()<=deadline,'inspection_deadline')


@contextmanager
def copied_store(owner, target, *, states=None, step=lambda *_:None, observe=lambda *_:None):
    require(owner.verified_inspection,'inspection_copy_required')
    with verified_copy(owner,target,states=states,step=step,observe=observe) as copy:
        key = owner.require(target)
        owner._inspection_permits[copy] = key
        try:
            with owner.direct_auxiliary(copy,read_only=True) as store:
                yield store
        finally:
            del owner._inspection_permits[copy]


@contextmanager
def reference_connection(owner, target, **kwargs):
    with verified_copy(owner,target,**kwargs) as copy:
        db = sqlite3.connect(copy.as_uri()+'?mode=ro',uri=True)
        try:
            db.execute('PRAGMA query_only=ON')
            require(db.execute('PRAGMA query_only').fetchone() == (1,), 'inspection_readback')
            yield db
        finally:
            try: db.close()
            except Exception:
                owner.unresolved = True
                raise
