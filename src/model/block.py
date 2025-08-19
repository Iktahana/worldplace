"""
Block model
"""
import math
from datetime import datetime, timezone
from typing import *

from pydantic import *


class BlockMetadata(BaseModel):
    author: Optional[str] = None
    author_ip: Optional[str] = None
    color: Optional[str] = None

    class Config:
        json_schema_extra = {
            "example": {
                "author": "demo_user",
                "author_ip": "192.168.1.1",
                "color": "#3498db"
            }
        }


class BlockInDB(BaseModel):
    ix: int
    iy: int
    create_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Optional[BlockMetadata] = None


def round_to_step(value: float, step: float) -> float:
    precision = max(0, -int(math.floor(math.log10(step))))
    return round(value, precision)


class BlockModel(BlockInDB):
    lon: Tuple[float, float]  # Source point
    lat: Tuple[float, float]  # Second point
    block_id: str
    visible_name_dd: str
    visible_name_dms: str
    metadata: Optional[Any] = None

    @classmethod
    def from_index(cls, ix: int, iy: int, step: float, **kwargs):
        west = round_to_step(ix * step, step)
        east = round_to_step((ix + 1) * step, step)
        south = round_to_step(iy * step, step)
        north = round_to_step((iy + 1) * step, step)
        return cls(
            ix=ix,
            iy=iy,
            lon=(west, east),
            lat=(south, north),
            block_id=f"{ix}#{iy}",
            visible_name_dd=f"({west}, {south})-({east}, {north})",
            visible_name_dms="...",
            **kwargs
        )

        # class Config:
        #     json_schema_extra = {
        #         "example": {
        #             "ix": 1,
        #             "iy": 1,
        #             "create_time": "2025-08-19T08:30:00.000Z",
        #             "metadata": {
        #                 "author": "demo_user",
        #                 "author_ip": "192.168.1.1",
        #                 "color": "#3498db"
        #             },
        #             "lon": [0.0001, 0.0002],
        #             "lat": [0.0001, 0.0002],
        #             "block_id": "00001#00001",
        #             "visible_name_dd": "Lat 0.0001°, Lon 0.0001°",
        #             "visible_name_dms": "0°0′0.36″N, 0°0′0.36″E"
        #         }
        #     }
