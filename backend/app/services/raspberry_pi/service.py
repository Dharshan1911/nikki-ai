import logging
import socket
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from uuid import UUID, uuid4

import paramiko
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.pi_host import PiHost
from app.schemas.linux import TerminalExecResponse
from app.schemas.pi import PiHostCreate
from app.services.raspberry_pi.host_keys import (
    SSHAuthenticationError,
    SSHHostKeyError,
    SSHHostKeyMismatchError,
    UnknownSSHHostError,
    compute_fingerprint,
    normalize_fingerprint,
    verify_host_key,
)
from app.services.security.secrets import SecretsVault

logger = logging.getLogger(__name__)


class RaspberryPiService:
    def __init__(self, db: AsyncSession, secrets: SecretsVault) -> None:
        self._db = db
        self._secrets = secrets

    async def list_hosts(self) -> list[PiHost]:
        result = await self._db.execute(select(PiHost).order_by(PiHost.name))
        return list(result.scalars().all())

    async def add_host(self, data: PiHostCreate) -> PiHost:
        fingerprint = None
        if data.host_key_fingerprint:
            fingerprint = normalize_fingerprint(data.host_key_fingerprint)
        host = PiHost(
            id=uuid4(),
            name=data.name,
            host=data.host,
            port=data.port,
            username=data.username,
            ssh_key_secret_name=data.ssh_key_secret_name,
            host_key_fingerprint=fingerprint,
            tags=data.tags,
        )
        self._db.add(host)
        await self._db.flush()
        return host

    async def probe_host_fingerprint(self, host_id: UUID, timeout: int = 30) -> str:
        """Fetch the live SSH host key fingerprint without authenticating."""
        host = await self._get_host(host_id)
        transport = self._open_transport_for_probe(host, timeout)
        try:
            remote_key = transport.get_remote_server_key()
            return compute_fingerprint(remote_key)
        finally:
            transport.close()

    async def trust_host(self, host_id: UUID, fingerprint: str) -> PiHost:
        """Verify fingerprint against the live host key and persist trust."""
        host = await self._get_host(host_id)
        expected = normalize_fingerprint(fingerprint)
        live = await self.probe_host_fingerprint(host_id)
        if live != expected:
            raise SSHHostKeyMismatchError(
                f"Supplied fingerprint does not match live host: expected {expected}, live {live}"
            )
        host.host_key_fingerprint = live
        await self._db.flush()
        logger.info("Trusted SSH host key for %s (%s)", host.name, host.host)
        return host

    async def get_host(self, host_id: UUID) -> PiHost:
        return await self._get_host(host_id)

    async def execute_remote(
        self, host_id: UUID, command: str, timeout: int = 60
    ) -> TerminalExecResponse:
        host = await self._get_host(host_id)
        client = await self._connect_ssh_client(host, timeout)
        try:
            _, stdout, stderr = client.exec_command(command, timeout=timeout)
            out = stdout.read().decode(errors="replace")
            err = stderr.read().decode(errors="replace")
            code = stdout.channel.recv_exit_status()
            await self._touch_host(host)
            return TerminalExecResponse(stdout=out, stderr=err, exit_code=code)
        finally:
            client.close()

    async def deploy_file(self, host_id: UUID, local_path: str, remote_path: str) -> str:
        host = await self._get_host(host_id)
        client = await self._connect_ssh_client(host)
        try:
            sftp = client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            await self._touch_host(host)
            return f"Deployed {local_path} -> {host.host}:{remote_path}"
        finally:
            client.close()

    async def list_services(self, host_id: UUID) -> list[dict]:
        result = await self.execute_remote(host_id, "systemctl list-units --type=service --no-pager")
        lines = [line for line in result.stdout.splitlines() if ".service" in line]
        return [{"line": line.strip()} for line in lines[:50]]

    async def read_sensor(self, host_id: UUID, sensor_type: str, address: str) -> dict:
        if sensor_type == "gpio":
            cmd = f"python3 -c \"import RPi.GPIO as GPIO; print('gpio', {address})\""
        else:
            cmd = f"python3 -c \"print('i2c', '{address}')\""
        result = await self.execute_remote(host_id, cmd)
        return {"sensor_type": sensor_type, "address": address, "output": result.stdout}

    def _open_transport_for_probe(self, host: PiHost, timeout: int = 30) -> paramiko.Transport:
        sock = socket.create_connection((host.host, host.port), timeout=timeout)
        transport = paramiko.Transport(sock)
        transport.start_client(timeout=timeout)
        return transport

    async def _connect_ssh_client(self, host: PiHost, timeout: int = 60) -> paramiko.SSHClient:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.RejectPolicy())

        transport = self._open_transport_for_probe(host, timeout)
        try:
            remote_key = transport.get_remote_server_key()
            verify_host_key(host.host_key_fingerprint, remote_key)

            trusted_keys = paramiko.HostKeys()
            trusted_keys.add(host.host, remote_key.get_name(), remote_key)
            client._host_keys = trusted_keys  # noqa: SLF001

            pkey = await self._load_private_key(host)
            transport.auth_publickey(host.username, pkey)
            if not transport.is_authenticated():
                raise SSHAuthenticationError(
                    f"SSH public key authentication failed for {host.username}@{host.host}"
                )

            client._transport = transport  # noqa: SLF001
            return client
        except SSHHostKeyError:
            transport.close()
            raise
        except Exception:
            transport.close()
            raise

    async def _load_private_key(self, host: PiHost) -> paramiko.PKey:
        if host.ssh_key_secret_name:
            key_data = await self._secrets.get(host.ssh_key_secret_name)
            if key_data:
                return self._parse_private_key(key_data)
        key_path = Path(settings.pi_ssh_key_path)
        if key_path.is_file():
            return self._parse_private_key(key_path.read_text())
        raise SSHAuthenticationError(
            f"No SSH private key available for host {host.name}. "
            "Configure ssh_key_secret_name or PI_SSH_KEY_PATH."
        )

    def _parse_private_key(self, key_data: str) -> paramiko.PKey:
        stream = StringIO(key_data)
        for key_cls in (
            paramiko.Ed25519Key,
            paramiko.ECDSAKey,
            paramiko.RSAKey,
            paramiko.DSSKey,
        ):
            stream.seek(0)
            try:
                return key_cls.from_private_key(stream)
            except paramiko.SSHException:
                continue
        raise SSHAuthenticationError("Unsupported or invalid SSH private key format")

    async def _touch_host(self, host: PiHost) -> None:
        host.last_seen_at = datetime.now(timezone.utc)
        await self._db.flush()

    async def _get_host(self, host_id: UUID) -> PiHost:
        result = await self._db.execute(select(PiHost).where(PiHost.id == host_id))
        host = result.scalar_one_or_none()
        if not host:
            raise ValueError(f"Pi host {host_id} not found")
        return host
