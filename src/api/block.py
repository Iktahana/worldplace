"""
For draw API
"""

from fastapi import APIRouter, Query

from src.db.mongodb import Mongo
from src.model.block import BlockModel
from src.place import block

router = APIRouter(
    tags=["Block"],
    prefix="/block",
)

db = Mongo(database="wp_blocks")

@router.get("/block", response_model=BlockModel, summary="Get block info by Earth coordinates.")
def get_block(
        latitude: float = Query(),
        longitude: float = Query()
):
    block_x, block_y = block.find_block_xy(latitude, longitude)
    return block.get_a_block(x=block_x, y=block_y, db_obj=db)

@router.get("/area/blocks_list", response_model=list[BlockModel], summary="Get block info list by Earth coordinates.")
def get_blocks_in_area(
        west: float, north: float, east: float, south: float
):
    return block.find_blocks_in_area(west, north, east, south)