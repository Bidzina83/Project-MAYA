"""Serialized, synthetic-only HTTP admission for S-A. No provider transport."""
from contextlib import closing
import hmac
import socket
import threading
import time

from ..governance import ActionDeniedError
from ..pilot_model_gate import strict_json


class OwnerAdmission:
    def __init__(self, token, deadline):
        self.token=token
        self.deadline=deadline
        self.owner=threading.current_thread()
        self.used=False

    def admit(self, path, token, raw):
        if threading.current_thread() is not self.owner:
            raise ActionDeniedError('lease_required')
        if path!='/v1/chat/completions': raise ActionDeniedError('route_rejected')
        if not isinstance(token,str) or not hmac.compare_digest(token,self.token):
            raise ActionDeniedError('unauthenticated')
        if self.used or time.monotonic()>=self.deadline:
            raise ActionDeniedError('turn_unavailable')
        if not 1<=len(raw)<=16384: raise ActionDeniedError('request_size')
        self.used=True
        return strict_json(raw)

    def receive(self, conn):
        """Read one bounded HTTP POST on the owner thread; no keepalive."""
        deadline=min(self.deadline,time.monotonic()+10)
        def read_byte():
            left=deadline-time.monotonic()
            if left<=0: raise ActionDeniedError('request_timeout')
            conn.settimeout(left)
            try: chunk=conn.recv(1)
            except socket.timeout as exc: raise ActionDeniedError('request_timeout') from exc
            if not chunk: raise ActionDeniedError('request_incomplete')
            if time.monotonic()>=deadline: raise ActionDeniedError('request_timeout')
            return chunk
        header=bytearray()
        while not header.endswith(b'\r\n\r\n'):
            header.extend(read_byte())
            if len(header)>8192: raise ActionDeniedError('request_size')
        lines=header[:-4].decode('ascii').split('\r\n')
        method,path,version=lines[0].split(' ')
        if method!='POST' or version!='HTTP/1.1': raise ActionDeniedError('route_rejected')
        headers={}
        for line in lines[1:]:
            name,value=line.split(':',1); name=name.lower()
            if name in headers: raise ActionDeniedError('request_invalid')
            headers[name]=value.strip()
        if 'transfer-encoding' in headers or 'content-encoding' in headers: raise ActionDeniedError('request_invalid')
        if path!='/v1/chat/completions': raise ActionDeniedError('route_rejected')
        authorization=headers.get('authorization','')
        if not hmac.compare_digest(authorization,'Bearer '+self.token): raise ActionDeniedError('unauthenticated')
        length=int(headers.get('content-length','0'))
        if not 1<=length<=16384: raise ActionDeniedError('request_size')
        raw=bytearray()
        while len(raw)<length: raw.extend(read_byte())
        return self.admit(path,authorization[7:],bytes(raw))

    def serve_once(self, listener, *, validate):
        """Run the actual accepted connection and validation on the owner."""
        if threading.current_thread() is not self.owner:
            raise ActionDeniedError('lease_required')
        if listener.getsockname()[0]!='127.0.0.1': raise ActionDeniedError('route_rejected')
        remaining=self.deadline-time.monotonic()
        if remaining<=0: raise ActionDeniedError('turn_unavailable')
        listener.settimeout(remaining)
        try: conn,peer=listener.accept()
        except socket.timeout as exc: raise ActionDeniedError('request_timeout') from exc
        with closing(conn):
            if peer[0]!='127.0.0.1': raise ActionDeniedError('unauthenticated')
            value=self.receive(conn)
            validate(value)
            # S-A stops before model approval. No answer or provider send.
            conn.settimeout(min(5,max(.001,self.deadline-time.monotonic())))
            conn.sendall(b'HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
