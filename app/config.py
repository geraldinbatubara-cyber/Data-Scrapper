from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    bps_api_key: str = getenv("BPS_API_KEY", "")
    bps_api_base_url: str = getenv(
        "BPS_API_BASE_URL", "https://webapi.bps.go.id/v1/api"
    ).rstrip("/")


settings = Settings()

