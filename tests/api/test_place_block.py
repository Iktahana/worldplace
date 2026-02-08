"""
測試放置區塊API的示例代碼
"""
import httpx
import json

# API端點URL
API_URL = "http://localhost:8000/block/place"

# 使用JSON正文發送請求的示例
async def test_place_block():
    # 區塊ID
    block_id = "00001#00001"

    # 元數據作為JSON正文
    metadata = {
        "author": "test_user",
        "author_ip": "127.0.0.1",
        "color": "#ff5733"
    }

    # 發送POST請求
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_URL}?block_id={block_id}",
            json=metadata,  # 注意這裡使用json參數
            headers={"Content-Type": "application/json"}
        )

    # 檢查響應
    if response.status_code == 200:
        result = response.json()
        print(f"成功放置區塊: {result}")
        return result
    else:
        print(f"放置區塊失敗: {response.status_code}, {response.text}")
        return None

# 使用curl命令行示例
"""
curl -X 'POST' \
  'http://localhost:8000/block/place?block_id=00001%2300001' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "author": "test_user",
  "author_ip": "127.0.0.1",
  "color": "#ff5733"
}'
"""

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_place_block())
