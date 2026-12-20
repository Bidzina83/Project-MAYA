"""Focused source probes; not the complete S-A acceptance matrix."""
from contextlib import closing
from pathlib import Path
import threading
import time

import pytest

from project_maya.governance import ActionDeniedError
from project_maya.memory.r2_snapshot_owner import Ownership, AdmissionJournal, EffectCommitment
from project_maya.memory.r2_store import R2Store


@pytest.fixture
def paths(tmp_path):
    state=tmp_path/'state'; state.mkdir(); (state/'ownership').mkdir()
    parent=tmp_path/'collections'; parent.mkdir()
    return state,parent,parent/'new'/'business.sqlite3'


def test_preopen_lock_required(paths):
    state,parent,target=paths
    owner=Ownership(state,parent)
    with pytest.raises(ActionDeniedError,match='lease_required'):
        owner.open(target,initialize=True)
    assert not target.parent.exists()
    with owner.acquire((target,),profile='fixture'):
        store=owner.create_collection(target)
        assert store.authority()=='unbound'
    assert store._connection is None
    with Ownership(state,parent).acquire((target,),profile='fixture'):
        pass


def test_pending_deletion_not_admission(paths):
    state,parent,target=paths
    owner=Ownership(state,parent)
    with owner.acquire((target,),profile='fixture'):
        store=owner.create_collection(target)
        journal=AdmissionJournal(owner,target,profile='fixture')
        ident=journal.begin('synthetic-operator','0'*64)
        store.begin_operation(ident.operation_id)
        store.acknowledge(ident.operation_id)
        assert not store.pending()
    next_owner=Ownership(state,parent)
    with next_owner.acquire((target,),profile='fixture'):
        with pytest.raises(ActionDeniedError,match='operation_unresolved'):
            AdmissionJournal(next_owner,target,profile='fixture').require_ready()


@pytest.mark.parametrize('effect',['delivery','publication'])
def test_commitment_refuses_pre_cancel(effect):
    boundary=EffectCommitment(time.monotonic()+2)
    boundary.cancel()
    with pytest.raises(ActionDeniedError,match='cancelled'):
        boundary.commit(effect)
    assert not boundary.committed


@pytest.mark.parametrize('effect',['delivery','publication'])
def test_commitment_retains_after_cancel(effect):
    boundary=EffectCommitment(time.monotonic()+2)
    boundary.commit(effect)
    boundary.cancel()
    assert boundary.committed=={effect}
