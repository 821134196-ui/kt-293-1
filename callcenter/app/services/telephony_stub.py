import asyncio
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.call import CallSession, CallState, CallDirection
from app.config import settings


class TelephonyStub:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def originate(
        self,
        caller_id: str,
        callee_id: str,
        direction: CallDirection = CallDirection.INBOUND,
        metadata: dict | None = None,
    ) -> CallSession:
        call_id = str(uuid.uuid4())
        session = CallSession(
            call_id=call_id,
            direction=direction,
            state=CallState.RINGING,
            caller_id=caller_id,
            callee_id=callee_id,
            metadata_json=metadata,
        )
        self.db.add(session)
        await self.db.flush()
        await self.db.refresh(session)
        return session

    async def answer(self, call_id: str) -> CallSession:
        result = await self.db.execute(
            select(CallSession).where(CallSession.call_id == call_id)
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError(f"Call {call_id} not found")
        session.state = CallState.CONNECTED
        session.answered_at = datetime.utcnow()
        await self.db.flush()
        return session

    async def hangup(self, call_id: str, cause: str = "normal") -> CallSession:
        result = await self.db.execute(
            select(CallSession).where(CallSession.call_id == call_id)
        )
        session = result.scalar_one_or_none()
        if not session:
            raise ValueError(f"Call {call_id} not found")
        session.state = CallState.ENDED
        session.ended_at = datetime.utcnow()
        if session.answered_at:
            session.duration_seconds = (session.ended_at - session.answered_at).total_seconds()
        await self.db.flush()
        return session

    async def play_audio(self, call_id: str, audio_url: str) -> dict:
        return {
            "call_id": call_id,
            "action": "play",
            "audio_url": audio_url,
            "status": "playing",
        }

    async def play_tts(self, call_id: str, text: str, voice: str | None = None) -> dict:
        return {
            "call_id": call_id,
            "action": "play_tts",
            "text": text,
            "voice": voice,
            "status": "playing",
        }

    async def collect_dtmf(self, call_id: str, timeout: int = 5, max_digits: int = 1) -> dict:
        return {
            "call_id": call_id,
            "action": "collect_dtmf",
            "timeout": timeout,
            "max_digits": max_digits,
            "status": "collecting",
        }

    async def bridge(self, call_id: str, target_endpoint: str) -> dict:
        return {
            "call_id": call_id,
            "action": "bridge",
            "target": target_endpoint,
            "status": "bridging",
        }

    async def hold(self, call_id: str, music_url: str | None = None) -> dict:
        return {
            "call_id": call_id,
            "action": "hold",
            "music_url": music_url,
            "status": "on_hold",
        }

    async def unhold(self, call_id: str) -> dict:
        return {
            "call_id": call_id,
            "action": "unhold",
            "status": "connected",
        }

    async def start_recording(self, call_id: str) -> dict:
        recording_id = str(uuid.uuid4())
        return {
            "call_id": call_id,
            "recording_id": recording_id,
            "action": "start_recording",
            "status": "recording",
            "storage_path": f"{settings.RECORDING_STORAGE_PATH}/{recording_id}.wav",
        }

    async def stop_recording(self, call_id: str, recording_id: str) -> dict:
        return {
            "call_id": call_id,
            "recording_id": recording_id,
            "action": "stop_recording",
            "status": "completed",
        }
