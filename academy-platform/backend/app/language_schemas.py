from datetime import datetime
from pydantic import BaseModel, ConfigDict


class CapabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    feature: str
    status: str
    evaluated_at: datetime | None
    limitations: str | None


class LanguageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    bcp47_default: str | None
    name: str
    native_name: str | None
    script: str | None
    family: str | None
    capabilities: list[CapabilityResponse]
