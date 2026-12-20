"""Local-only disposable TLS certificates and receivers for readiness tests."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import ipaddress
from pathlib import Path
import socket
import ssl
import threading

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


def certificates(root, *, dns_name=None):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=False)
    now = datetime.now(timezone.utc)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Maya disposable offline test CA")])
    ca = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
          .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
          .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=2))
          .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
          .add_extension(x509.SubjectKeyIdentifier.from_public_key(ca_key.public_key()), critical=False)
          .add_extension(x509.KeyUsage(False, False, False, False, False, True, True, False, False), critical=True)
          .sign(ca_key, hashes.SHA256()))
    (root / "ca.pem").write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    for kind in ("valid", "wrong_name", "expired"):
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        server_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Maya loopback test server")])
        cert = (x509.CertificateBuilder().subject_name(server_name).issuer_name(name)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=2))
                .not_valid_after(now - timedelta(days=1) if kind == "expired" else now + timedelta(days=1))
                .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
                .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
                .add_extension(x509.KeyUsage(True, False, True, False, False, False, False, False, False), critical=True)
                .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
                .add_extension(x509.SubjectAlternativeName([
                    x509.DNSName(dns_name + (".invalid" if kind == "wrong_name" else ""))
                    if dns_name else x509.IPAddress(ipaddress.ip_address(
                        "127.0.0.2" if kind == "wrong_name" else "127.0.0.1"))]), critical=False)
                .sign(ca_key, hashes.SHA256()))
        (root / (kind + ".pem")).write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        (root / (kind + ".key")).write_bytes(key.private_bytes(serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return root


def secure_server(server, certs, kind="valid"):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(certs / (kind + ".pem")), str(certs / (kind + ".key")))
    # Handshake in the handler thread, not the accepting thread. Shutdown stays bounded.
    original = server.get_request
    def get_request():
        sock, address = original()
        sock.settimeout(2)
        return context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), address
    server.get_request = get_request
    server.daemon_threads = True
    return server


@contextmanager
def stalled_peer():
    """Accept TCP but never complete TLS; always close and join the owner."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    listener.settimeout(.1)
    stop = threading.Event()
    def worker():
        while not stop.is_set():
            try:
                client, _ = listener.accept()
            except socket.timeout:
                continue
            with client:
                stop.wait(2)
            break
    thread = threading.Thread(target=worker)
    thread.start()
    try:
        yield listener.getsockname()[1]
    finally:
        stop.set()
        thread.join(3)
        listener.close()
        assert not thread.is_alive()
