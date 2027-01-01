import os
from pathlib import Path
from temporalio.client import Client,TLSConfig
async def connect():
    cert=os.getenv("TEMPORAL_CLIENT_CERT")
    key=os.getenv("TEMPORAL_CLIENT_KEY")
    ca=os.getenv("TEMPORAL_CA")
    if bool(cert)!=bool(key):raise ValueError("both client certificate and key required")
    tls=TLSConfig(server_root_ca_cert=Path(ca).read_bytes() if ca else None,client_cert=Path(cert).read_bytes() if cert else None,client_private_key=Path(key).read_bytes() if key else None) if cert or ca or os.getenv("TEMPORAL_TLS")=="1" else False
    return await Client.connect(os.environ["TEMPORAL_ADDRESS"],namespace=os.getenv("TEMPORAL_NAMESPACE","default"),tls=tls)
