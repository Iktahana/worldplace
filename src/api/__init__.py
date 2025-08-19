"""
API Settings
"""
import os

__DEFAULT_ALLOWED_COLORS__ = [
    None, "#000000", "#ffffff", "#0000ff", "#ff0000", "#00ff00", "#ffff00", "#ff00ff", "#800080", "#808000", "#808080",
]
_allowed_colors_raw = os.environ.get("API_ALLOWED_COLORS", "").strip()

if _allowed_colors_raw:
    # 去掉空格，分割成清單
    __ALLOWED_COLORS__ = [c for c in _allowed_colors_raw.replace(" ", "").split(",") if c]
else:
    # 如果環境變數沒有設定 → 用預設
    __ALLOWED_COLORS__ = __DEFAULT_ALLOWED_COLORS__

__GET_BLOCKS_MAXIMUM__ = int(os.environ.get("API_BLOCKS_IN_RANGE_MAXIMUM", "1000000"))
