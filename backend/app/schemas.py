from typing import Any,Dict,List,Optional

from pydantic import BaseModel, Field

class Landmark(BaseModel):
    x:float
    y:float
    z:float

class PredictRequest(BaseModel):
    landmarks: List[Landmark] = Field(min_length=21, max_length=21)

class PredictResponse(BaseModel):
    gesture: str
    confidence: float
    metadata: Dict[str, Any]

class ControlRequest(BaseModel):
    gesture: str
    action: str

class ControlResponse(BaseModel):
    status: str
    current_track: Optional[str] = None

class CollectRequest(BaseModel):
    label: str
    take_id: str
    landmarks: List[Landmark] = Field(min_length=21, max_length=21)

class CollectResponse(BaseModel):
    status: str

class DatasetStats(BaseModel):
    total: int
    counts: Dict[str, int]

class AuthStatus(BaseModel):
    logged_in: bool
    display_name: Optional[str] = None
    product: Optional[str] = None

class NowPlaying(BaseModel):
    is_playing: bool
    track: Optional[str] = None