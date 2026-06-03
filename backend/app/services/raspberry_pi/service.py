import logging
from io import StringIO
from uuid import UUID, uuid4

import paramiko
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.pi_host import PiHost
from app.schemas.linux import TerminalExecResponse
from app.schemas.pi import PiHostCreate, PiHostResponse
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
        host = PiHost(
            id=uuid4(),
            name=data.name,
            host=data.host,
            port=data.port,
            username=data.username,
            ssh_key_secret_name=data.ssh_key_secret_name,
            tags=data.tags,
        )
        self._db.add(host)
        await self._db.flush()
        return host

    async def execute_remote(
        self, host_id: UUID, command: str, timeout: int = 60
    ) -> TerminalExecResponse:
        host = await self._get_host(host_id)
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        key_path = settings.pi_ssh_key_path
        if host.ssh_key_secret_name:
            key_data = await self._secrets.get(host.ssh_key_secret_name)
            if key_data:
                key = paramiko.RSAKey.from_private_key(StringIO(key_data))
                client.connect(host.host, port=host.port, username=host.username, pkey=key, timeout=timeout)
            else:
                client.connect(host.host, port=host.port, username=host.username, timeout=timeout)
        else:
            client.connect(host.host, port=host.port, username=host.username, key_filename=key_path, timeout=timeout)
        _, stdout, stderr = client.exec_command(command, timeout=timeout)
        out = stdout.read().decode(errors="replace")
        err = stderr.read().decode(errors="replace")
        code = stdout.channel.recv_exit_status()
        client.close()
        return TerminalExecResponse(stdout=out, stderr=err, exit_code=code)

    async def deploy_file(self, host_id: UUID, local_path: str, remote_path: str) -> str:
        host = await self._get_host(host_id)
        transport = paramiko.Transport((host.host, host.port))
        transport.connect(username=host.username, key_filename=settings.pi_ssh_key_path)
        sftp = paramiko.SFTPClient.from_transport(transport)
        sftp.put(local_path, remote_path)
        sftp.close()
        transport.close()
        return f"Deployed {local_path} -> {host.host}:{remote_path}"

    async def list_services(self, host_id: UUID) -> list[dict]:
        result = await self.execute_remote(host_id, "systemctl list-units --type=service --no-pager")
        lines = [l for l in result.stdout.splitlines() if ".service" in l]
        return [{"line": line.strip()} for line in lines[:50]]

    async def read_sensor(self, host_id: UUID, sensor_type: str, address: str) -> dict:
        if sensor_type == "gpio":
            cmd = f"python3 -c \"import RPi.GPIO as GPIO; print('gpio', {address})\""
        else:
            cmd = f"python3 -c \"print('i2c', '{address}')\""
        result = await self.execute_remote(host_id, cmd)
        return {"sensor_type": sensor_type, "address": address, "output": result.stdout}

    async def _get_host(self, host_id: UUID) -> PiHost:
        result = await self._db.execute(select(PiHost).where(PiHost.id == host_id))
        host = result.scalar_one_or_none()
        if not host:
            raise ValueError(f"Pi host {host_id} not found")
        return host
