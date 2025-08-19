"""
Basic Parameters
"""
__STEP__ : float = 1e-4  # 0.0001° (= 360° / 3,600,000)
__X_MAX__  : int = int(round(360.0 / __STEP__))  # 3,600,000
__Y_MAX__ : int = int(round(180.0 / __STEP__))  # 1,800,000
# __EPS__    : float = 1e-12  # 半開区間の右/下境界除外用
