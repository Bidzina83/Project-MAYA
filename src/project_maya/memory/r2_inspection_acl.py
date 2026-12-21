"""Fail-closed Windows DACL comparison for the disposable inspection area."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import struct

from ..governance import ActionDeniedError
from .r2_store import canonical


def require(ok):
    if not ok:
        raise ActionDeniedError('inspection_access_boundary')


def descriptor(path):
    """Compare effective, ordered basic ACEs; unsupported ACLs are refused."""
    path=canonical(path)
    adv=ctypes.WinDLL('advapi32',use_last_error=True)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    ptr=ctypes.c_void_p
    get=adv.GetNamedSecurityInfoW
    get.argtypes=(wintypes.LPWSTR,wintypes.DWORD,wintypes.DWORD,
                  ctypes.POINTER(ptr),ctypes.POINTER(ptr),ctypes.POINTER(ptr),ctypes.POINTER(ptr),ctypes.POINTER(ptr))
    get.restype=wintypes.DWORD
    length=adv.GetLengthSid; length.argtypes=(ptr,); length.restype=wintypes.DWORD
    valid=adv.IsValidSid; valid.argtypes=(ptr,); valid.restype=wintypes.BOOL
    acl_valid=adv.IsValidAcl; acl_valid.argtypes=(ptr,); acl_valid.restype=wintypes.BOOL
    free=kernel.LocalFree; free.argtypes=(ptr,); free.restype=ptr
    owner=ptr(); dacl=ptr(); sd=ptr()
    name=str(path)
    name='\\\\?\\UNC\\'+name[2:] if name.startswith('\\\\') else '\\\\?\\'+name
    status=get(name,1,0x5,ctypes.byref(owner),None,ctypes.byref(dacl),None,ctypes.byref(sd))
    try:
        require(status==0 and sd.value and owner.value and dacl.value and valid(owner) and acl_valid(dacl))
        owner_bytes=ctypes.string_at(owner,length(owner)).hex()
        header=ctypes.string_at(dacl,8)
        _,_,size,count,_=struct.unpack('<BBHHH',header)
        require(8<=size<=65535 and count>0)
        raw=ctypes.string_at(dacl,size); offset=8; aces=[]
        for _ in range(count):
            require(offset+4<=size)
            kind,flags,ace_size=struct.unpack_from('<BBH',raw,offset)
            require(ace_size>=4 and offset+ace_size<=size)
            require(kind in (0,1) and ace_size>=16)
            mask=struct.unpack_from('<I',raw,offset+4)[0]
            sid=raw[offset+8:offset+ace_size]
            require(len(sid)>=8 and len(sid)==8+4*sid[1] and sid[0]==1)
            # Keep propagation and inherit-only semantics. Windows can mark
            # the identical rule inherited on the newly created object.
            aces.append([kind,flags & ~0x10,mask,sid.hex()])
            offset+=ace_size
        require(bool(aces))
        return {'owner':owner_bytes,'ordered_aces':aces}
    finally:
        if sd.value: free(sd)


def equivalent_boundary(reference,path):
    expected=descriptor(reference); observed=descriptor(path)
    require(expected==observed)
    # Do not put principal SIDs or descriptors in routine reports.
    return hashlib.sha256(json.dumps(observed,sort_keys=True).encode()).hexdigest()
