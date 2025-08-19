from __future__ import annotations

from datetime import datetime, timezone
from math import floor, fmod
from typing import Any, Optional, Tuple, List

from pydantic import BaseModel, Field

# ======================
# 基本パラメータ
# ======================
STEP: float = 1e-4  # 0.0001° (= 360° / 3,600,000)
X_MAX: int = int(round(360.0 / STEP))  # 3,600,000
Y_MAX: int = int(round(180.0 / STEP))  # 1,800,000
EPS: float = 1e-12  # 半開区間の右/下境界除外用

# ======================
# 角度正規化ユーティリティ
# ======================
def norm_lon360(lon_deg: float) -> float:
    """経度を [0,360) に正規化。"""
    x = fmod(lon_deg, 360.0)
    if x < 0:
        x += 360.0
    return x

def lat_to_real(lat_any: float) -> float:
    """
    緯度入力を地理実値 [-90,90] に正規化。
    - 入力が [-90,90] ならそのまま。
    - 入力が 0..360 の正数表現なら real = lat_any/2 - 90 に写像。
    """
    if -90.0 <= lat_any <= 90.0:
        return lat_any
    lat360 = norm_lon360(lat_any)  # 0..360
    real = lat360 / 2.0 - 90.0             # -> [-90,90]
    # 端の丸め
    if real < -90.0:
        real = -90.0
    if real > 90.0:
        real = 90.0
    return real

def lat_real_to_360(lat_real: float) -> float:
    """地理実値 [-90,90] を 0..360 の正数表現へ写像。"""
    return (lat_real + 90.0) * 2.0

# ======================
# 索引・境界計算
# ======================
def xy_from_lonlat(lon_deg: float, lat_deg: float) -> Tuple[int, int]:
    """
    経緯 -> 格子インデックス (x,y)。
    原点：本初子午線(0°)×最北帯の左上角（北極点そのものではない）。
    半開区間：lon∈[x*STEP,(x+1)*STEP)、lat∈(90-(y+1)*STEP, 90-y*STEP]
    入力：lon∈[-180,180] or [0,360)、lat∈[-90,90] or [0,360)
    """
    # 緯度は実値に
    lat_real = lat_to_real(lat_deg)
    # y：北→南
    y = floor((90.0 - max(-90.0, min(90.0, lat_real))) / STEP)
    if y < 0:
        y = 0
    if y >= Y_MAX:
        y = Y_MAX - 1
    # 経度は 0..360
    lon360 = norm_lon360(lon_deg)
    x = floor(lon360 / STEP)
    if x >= X_MAX:
        x = X_MAX - 1
    return int(x), int(y)

def bounds_from_xy_real(x: int, y: int) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """
    実値境界（lon:[0,360), lat:(-90,90]）を返す。
    lon = [left,right) ／ lat = (south,north]（半開）
    """
    if not (0 <= x < X_MAX and 0 <= y < Y_MAX):
        raise ValueError("x 或 y 超出合法索引範圍")
    left = x * STEP
    right = (x + 1) * STEP
    north = 90.0 - y * STEP
    south = 90.0 - (y + 1) * STEP
    return (left, right), (south, north)

def bounds_from_xy_360(x: int, y: int) -> Tuple[Tuple[float, float], Tuple[float, float]]:
    """
    出力用境界：経緯とも 0..360 表示に変換。
    - 経度はそのまま [0,360)
    - 緯度は (-90,90] を 0..360 に写像（(lat+90)*2）
    """
    (left, right), (south_real, north_real) = bounds_from_xy_real(x, y)
    south360 = lat_real_to_360(south_real)
    north360 = lat_real_to_360(north_real)
    return (left, right), (south360, north360)

# ======================
# 表示ユーティリティ（0..360）
# ======================
def _deg_to_dms360(deg_0_360: float) -> str:
    """0..360 の度を DMS 文字列へ。方位記号は付けない。"""
    d0 = norm_lon360(deg_0_360)
    d = int(d0)
    m_float = (d0 - d) * 60.0
    m = int(m_float)
    s = (m_float - m) * 60.0
    return f'{d}°{m}\'{s:.3f}"'

def center_from_bounds_360(lon_bounds_0_360: Tuple[float, float],
                           lat_bounds_0_360: Tuple[float, float]) -> Tuple[float, float]:
    """半開規則に基づく格中心（経緯とも 0..360）。"""
    left, right = lon_bounds_0_360
    south360, north360 = lat_bounds_0_360
    cx = norm_lon360((left + right) * 0.5)
    cy = norm_lon360((south360 + north360) * 0.5)
    return cx, cy

# ======================
# モデル
# ======================
class BlockMetadata(BaseModel):
    author: Optional[str] = Field(default=None, examples=["<NAME>"])
    author_ip: Optional[str] = Field(default=None, examples=["1.1.1.1"])
    attribution: Optional[str] = Field(
        default=None,
        examples=["This block is a derivative work of a block created by <NAME> (https://github.com/jason-chao/place-blocks)."]
    )
    color: Optional[str] = None

class BlockInDB(BaseModel):
    """
    原点は「本初子午線×最北帯の左上角」。北極点ではない。
    方塊は正方形、辺長 = 0.0001°（= 360°/3,600,000）。赤道で約 11.12 m。
    x: 0..3,599,999（経度方向、本初子午線から東へ）
    y: 0..1,799,999（緯度方向、北から南へ）
    半開区間：lon∈[L,R)、lat∈(S,N]。内部は実値、出力は経緯とも 0..360。
    """
    x: int
    y: int
    create_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Optional[BlockMetadata] = None

    @property
    def block_id(self) -> str:
        return f"{self._pad7(self.x)}#{self._pad7(self.y)}"

    @property
    def lon(self) -> Tuple[float, float]:
        """経度境界 [left,right)（0..360）。"""
        lon_b, _ = bounds_from_xy_360(self.x, self.y)
        return lon_b

    @property
    def lat(self) -> Tuple[float, float]:
        """緯度境界 (south,north]（0..360 表示）。"""
        _, lat_b = bounds_from_xy_360(self.x, self.y)
        return lat_b

    @property
    def visible_name_dd(self) -> str:
        """格中心（経緯とも 0..360）の DD 表示。"""
        cx, cy = center_from_bounds_360(self.lon, self.lat)
        return f"{cy:.6f},{cx:.6f}"

    @property
    def visible_name_dms(self) -> str:
        """格中心（経緯とも 0..360）の DMS 表示（方位記号なし）。"""
        cx, cy = center_from_bounds_360(self.lon, self.lat)
        return f"{_deg_to_dms360(cy)}, {_deg_to_dms360(cx)}"

    @staticmethod
    def _pad7(n: int) -> str:
        return f"{n:07d}"

class BlockModel(BlockInDB):
    """
    伝達用拡張。block_id/visible_name_* は x,y から自動導出。
    """
    block_id: Optional[str] = None
    visible_name_dd: Optional[str] = None
    visible_name_dms: Optional[str] = None
    metadata: Optional[Any] = None
