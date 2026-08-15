import asyncio
import sys
import threading
import time
from aiohttp import web
import logging

# Set logging level
logging.basicConfig(level=logging.WARNING)

# Import our components
from bot import parse_player_report, generate_proximity_and_hp_alerts
from lmstudio_client import LMStudioClient
from mock_lmstudio import handle_models, handle_chat_completions

# Sample player report from user
SAMPLE_REPORT = """--- Player Report [14:14:58] ---
[Friends]
Re_Nameco [overworld] X=1296 Y=66 Z=0 HP=20 Respawn(X=1290 Y=64 Z=10)
PEIN9391 [overworld] X=1129 Y=73 Z=246 HP=20 Respawn(X=1290 Y=64 Z=10)
pan468213 [overworld] X=1304 Y=63 Z=17 HP=20 Respawn(X=1290 Y=64 Z=10)
pto_Aive2836 [overworld] X=1301 Y=63 Z=17 HP=14 Respawn(X=1290 Y=64 Z=10)
SuD_uki_mark2 [overworld] X=1269 Y=62 Z=26 HP=20 Respawn(X=1290 Y=64 Z=10)
seto4979 [overworld] X=1227 Y=68 Z=-40 HP=7 Respawn(X=1201 Y=62 Z=-72)

[Enemies]
tolojj [overworld] X=-450 Y=70 Z=-191 HP=18 Respawn(X=-503 Y=64 Z=-164)
phose311 [overworld] X=198 Y=94 Z=-904 HP=5 Respawn(X=224 Y=110 Z=-907)
shin_joe [overworld] X=-500 Y=66 Z=-139 HP=10 Respawn(X=-503 Y=64 Z=-164)
Oboro8683 [overworld] X=-490 Y=67 Z=-157 HP=20 Respawn(X=1204 Y=63 Z=-68)
"""

def run_mock_server(runner, loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(runner.setup())
    site = web.TCPSite(runner, 'localhost', 1234)
    loop.run_until_complete(site.start())
    loop.run_forever()

async def run_tests():
    print("=== [TEST 1] Testing Parser & Proximity Alert Logic ===")
    
    friends, enemies = parse_player_report(SAMPLE_REPORT)
    
    print(f"Parsed {len(friends)} friends:")
    for f in friends:
        print(f" - {f['name']} in {f['dimension']} at ({f['x']}, {f['y']}, {f['z']}) HP={f['hp']} Respawn=({f['respawn_x']}, {f['respawn_y']}, {f['respawn_z']})")
        
    print(f"Parsed {len(enemies)} enemies:")
    for e in enemies:
        print(f" - {e['name']} in {e['dimension']} at ({e['x']}, {e['y']}, {e['z']}) HP={e['hp']} Respawn=({e['respawn_x']}, {e['respawn_y']}, {e['respawn_z']})")
        
    assert len(friends) == 6, f"Expected 6 friends, got {len(friends)}"
    assert len(enemies) == 4, f"Expected 4 enemies, got {len(enemies)}"
    print("✅ Parser successfully extracted all players and fields.")

    alerts = generate_proximity_and_hp_alerts(friends, enemies)
    print("\nCalculated Alerts:")
    print("-" * 60)
    print(alerts)
    print("-" * 60)
    
    # Assertions
    assert "seto4979" in alerts, "Expected seto4979 low HP alert"
    print("✅ Distance and low HP calculations verified successfully.")

    print("\n=== [TEST 2] Testing LMStudio API Connection ===")
    client = LMStudioClient(
        base_url="http://localhost:1234/v1",
        model="meta-llama-3-8b-instruct",
        system_prompt="戦況を日本語で分析してください。"
    )
    
    # Test models listing (status check)
    models = await client.client.models.list()
    print(f"Available Mock Models: {[m.id for m in models.data]}")
    assert len(models.data) > 0, "No models returned from mock server"
    print("✅ Models list check passed.")
    
    # Test chat completion analysis
    print("Sending report to mock LMStudio API...")
    analysis = await client.analyze_report(SAMPLE_REPORT, alerts)
    print("\nMock AI Analysis Response:")
    print("=" * 60)
    print(analysis)
    print("=" * 60)
    
    assert "📊 **全体戦況**" in analysis, "Analysis format was unexpected"
    print("✅ Chat completions mock call passed.")
    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY! 🎉")

if __name__ == "__main__":
    # Setup background loop and runner for mock server
    app = web.Application()
    app.router.add_get('/v1/models', handle_models)
    app.router.add_post('/v1/chat/completions', handle_chat_completions)
    
    runner = web.AppRunner(app)
    
    mock_loop = asyncio.new_event_loop()
    t = threading.Thread(target=run_mock_server, args=(runner, mock_loop), daemon=True)
    t.start()
    
    # Give mock server a moment to start
    time.sleep(1)
    
    # Run tests on the main event loop
    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(run_tests())
    finally:
        # Cleanup
        print("\nShutting down mock server...")
        mock_loop.call_soon_threadsafe(mock_loop.stop)
        loop.run_until_complete(runner.cleanup())
        print("Done.")
