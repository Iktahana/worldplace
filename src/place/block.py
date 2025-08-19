from src.db.mongodb import Mongo
from src.model.block import *

from src.model import __X_MAX__, __Y_MAX__, __STEP__

def find_block_xy(latitude: float, longitude: float) -> Tuple[int, int]:
    """
    Return the coordinates (x, y) from any longitude and latitude (lon: [-180,180] or [0,360), lat: [-90,90] or [0,360)).
    Note: The argument order is (lat, lon), but xy_from_lonlat is (lon, lat).
    """
    x, y = xy_from_lonlat(longitude, latitude)
    return x, y


def get_a_block(x: int, y: int, db_obj: Mongo) -> BlockModel:
    """
    Build a BlockModel from the index.
    """
    if not (0 <= x < __X_MAX__ and 0 <= y < __Y_MAX__):
        raise ValueError("x or y outside the legal index range.")

    _db = db_obj.connect_to_mongodb()
    _db_block = _db.hot_blocks.find_one({"x": x, "y": y})

    return BlockModel()


def get_blocks_in_range(point_a: tuple[int, int], point_b: tuple[int, int], db_obj) -> List[BlockModel]:
    """
    Take the BlockModel list according to the index rectangle range (x1,y1) ~ (x2,y2).
    The order of point_a, point_b will be automatically corrected.
    """

    x1, y1 = point_a
    x2, y2 = point_b

    # 自動排序，確保 x1<=x2, y1<=y2
    x_min, x_max = sorted((x1, x2))
    y_min, y_max = sorted((y1, y2))

    if not (0 <= x_min < __X_MAX__ and 0 <= x_max < __X_MAX__ and 0 <= y_min < __Y_MAX__ and 0 <= y_max < __Y_MAX__):
        raise ValueError("x or y outside the legal index range.")

    _db = db_obj.connect_to_mongodb()

    # 從資料庫找出範圍內的已存在方塊
    cursor = _db.hot_blocks.find({
        "x": {"$gte": x_min, "$lte": x_max},
        "y": {"$gte": y_min, "$lte": y_max}
    })

    results: List[BlockModel] = []
    existing = {(doc["x"], doc["y"]): doc for doc in cursor}

    # 保證矩形範圍內的每個格子都有 BlockModel，沒資料庫紀錄的也生成空的
    for y in range(y_min, y_max + 1):
        for x in range(x_min, x_max + 1):
            if (x, y) in existing:
                doc = existing[(x, y)]
                bm = BlockModel(
                    x=doc["x"],
                    y=doc["y"],
                    create_time=doc.get("create_time", datetime.now(timezone.utc)),
                    metadata=doc.get("metadata"),
                )
            else:
                bm = BlockModel(
                    x=x,
                    y=y,
                    create_time=datetime.now(timezone.utc),
                )
            results.append(bm)

    return results


def find_blocks_in_area(west: float, north: float, east: float, south: float, margin: float = 1.0) -> List[BlockModel]:
    """
    経緯矩形から格集合を取得（半開：lon∈[west,east)、lat∈(south,north]）。
    - 入力は lon∈[-180,180] or [0,360)、lat∈[-90,90] or [0,360)
    - 国際日付変更線跨ぎは自動分割
    - margin: 浮動小数点。>0 の場合は四辺を外に拡張、<0 の場合は内側に縮小（単位:度）。
    返値は (y,x) スキャン順の BlockModel リスト。
    """
    EPS = 1e-12

    # --- apply margin ---
    west -= margin
    east += margin
    north += margin
    south -= margin

    # 緯度を地理実値 [-90,90] に正規化
    def _lat_to_real(lat_any: float) -> float:
        if -90.0 <= lat_any <= 90.0:
            return lat_any
        lat360 = norm_lon360(lat_any)
        real = lat360 / 2.0 - 90.0
        return max(-90.0, min(90.0, real))

    # 経度 [0,360)
    w = norm_lon360(west)
    e = norm_lon360(east)

    # 緯度実値
    n_real = _lat_to_real(north)
    s_real = _lat_to_real(south)
    if n_real < s_real:
        n_real, s_real = s_real, n_real
    n_real = min(90.0, max(-90.0, n_real))
    s_real = min(90.0, max(-90.0, s_real))
    if n_real <= s_real:
        return []

    # y 範囲
    y_start = floor((90.0 - n_real) / __STEP__)
    y_start = max(0, min(__Y_MAX__ - 1, y_start))
    y_end = floor((90.0 - (s_real + EPS)) / __STEP__)
    y_end = max(0, min(__Y_MAX__ - 1, y_end))
    if y_start > y_end:
        return []

    # x 範囲
    def _x_ranges(w0: float, e0: float) -> List[tuple[int, int]]:
        if w0 == e0:
            return [(0, __X_MAX__ - 1)]
        if w0 < e0:
            xs = floor(w0 / __STEP__)
            xe = floor((e0 - EPS) / __STEP__)
            xs = max(0, min(__X_MAX__ - 1, xs))
            xe = max(0, min(__X_MAX__ - 1, xe))
            if xs > xe:
                return []
            return [(xs, xe)]
        else:
            r1 = (floor(w0 / __STEP__), __X_MAX__ - 1)
            r2 = (0, floor((e0 - EPS) / __STEP__))
            r1 = (max(0, min(__X_MAX__ - 1, r1[0])), max(0, min(__X_MAX__ - 1, r1[1])))
            r2 = (max(0, min(__X_MAX__ - 1, r2[0])), max(0, min(__X_MAX__ - 1, r2[1])))
            out: List[tuple[int, int]] = []
            if r1[0] <= r1[1]:
                out.append(r1)
            if r2[0] <= r2[1]:
                out.append(r2)
            return out

    xranges = _x_ranges(w, e)
    if not xranges:
        return []

    # 掃引生成
    now = datetime.now(timezone.utc)
    blocks: List[BlockModel] = []
    for y in range(y_start, y_end + 1):
        for xs, xe in xranges:
            for x in range(xs, xe + 1):
                blocks.append(BlockModel(x=x, y=y, create_time=now))
    return blocks


def place_a_block(latitude: float, longitude: float, metadata: dict[str, Any] | None = None) -> BlockModel:
    """
    任意点をその所属格に割り当てて BlockModel を生成。metadata は BlockMetadata にマッピング。
    """
    x, y = find_block_xy(latitude, longitude)
    now = datetime.now(timezone.utc)
    if metadata:
        try:
            md = BlockMetadata(**metadata)
            return BlockModel(x=x, y=y, metadata=md, create_time=now)
        except Exception:
            # 構造が合わない場合はそのまま Any として保持
            return BlockModel(x=x, y=y, metadata=metadata, create_time=now)
    return BlockModel(x=x, y=y, create_time=now)
