import json
import logging
from aiohttp import web

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def handle_models(request):
    """
    Mock endpoint for GET /v1/models
    """
    logger.info("Received request for model list.")
    data = {
        "object": "list",
        "data": [
            {
                "id": "meta-llama-3-8b-instruct",
                "object": "model",
                "owned_by": "organization",
                "permission": []
            }
        ]
    }
    return web.json_response(data)

async def handle_chat_completions(request):
    """
    Mock endpoint for POST /v1/chat/completions
    """
    logger.info("Received request for chat completion.")
    try:
        body = await request.json()
        logger.info(f"Payload: {json.dumps(body, indent=2, ensure_ascii=False)}")
    except Exception as e:
        logger.error(f"Failed to parse JSON body: {e}")
        return web.json_response({"error": "Invalid JSON"}, status=400)

    # Extract user message to see what was sent (optional)
    messages = body.get("messages", [])
    user_message = ""
    for msg in messages:
        if msg.get("role") == "user":
            user_message = msg.get("content", "")

    # Generate a realistic mock response simulating the Minecraft tactical analysis
    mock_analysis = (
        "📊 **全体戦況**\n"
        "味方チームはオーバーワールドのX=1300付近に強固な集団を作っていますが、"
        "敵チームがX=-450からX=-500のエリア（約1800ブロック離れた位置）に集結しており、即座の交戦リスクは低いです。\n\n"
        "⚠️ **緊急アラート**\n"
        "- **phose311 (敵)**: HPが非常に低く (HP: 5.0)、単独行動中です。奇襲のチャンスです。\n"
        "- **seto4979 (味方)**: HPが低下しています (HP: 7.0)。安全な場所（X=1201 Z=-72のリスポーン地点付近）で回復するか、味方との合流を推奨します。\n\n"
        "🎯 **敵チームの動向**\n"
        "- 敵プレイヤー `shin_joe` と `Oboro8683`、および `tolojj` が **X=-450〜-500, Z=-139〜-191** の狭いエリアに密集しています。何らかの基地建設、あるいは集合地点としている可能性が高いです。\n"
        "- 敵プレイヤー `phose311` は大きく離れた北方向 (Z=-904) に単独で位置しています。\n\n"
        "⚔️ **推奨作戦**\n"
        "1. **戦力合流と保護**: HPが低い `seto4979` を本隊（X=1300付近の `Re_Nameco` や `pan468213`）に合流させ、体制を整えてください。\n"
        "2. **敵前線の監視**: 敵が固まっている X=-500 エリアへの進出は慎重に行い、斥候を立てて動向を監視してください。"
    )

    response_data = {
        "id": "chatcmpl-mock12345",
        "object": "chat.completion",
        "created": 1677858247,
        "model": body.get("model", "meta-llama-3-8b-instruct"),
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": mock_analysis
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 200,
            "total_tokens": 300
        }
    }

    return web.json_response(response_data)

def main():
    app = web.Application()
    app.router.add_get('/v1/models', handle_models)
    app.router.add_post('/v1/chat/completions', handle_chat_completions)

    port = 1234
    logger.info(f"Starting mock LMStudio API Server on http://localhost:{port}...")
    web.run_app(app, host='localhost', port=port)

if __name__ == "__main__":
    main()
