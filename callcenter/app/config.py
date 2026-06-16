from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "CallCenter ACD/IVR"
    DATABASE_URL: str = "sqlite+aiosqlite:///./callcenter.db"
    ACD_DEFAULT_STRATEGY: str = "longest_wait"
    QUEUE_TIMEOUT_SECONDS: int = 120
    QUEUE_OVERFLOW_ENABLED: bool = True
    SLA_TARGET_SECONDS: int = 20
    SLA_TARGET_PERCENT: float = 80.0
    AFTER_CALL_WORK_SECONDS: int = 30
    RING_TIMEOUT_SECONDS: int = 25
    RECORDING_STORAGE_PATH: str = "/tmp/recordings"
    OUTBOUND_MAX_RETRIES: int = 3
    OUTBOUND_RETRY_INTERVAL_SECONDS: int = 300
    OUTBOUND_COMPLIANCE_DNC_ENABLED: bool = True
    OUTBOUND_MAX_CALLS_PER_DAY_PER_NUMBER: int = 3

    class Config:
        env_prefix = "CC_"


settings = Settings()
