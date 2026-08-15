# Minecraft Faction Analyzer Bot (Discord & LMStudio)

このプロジェクトは、Minecraftサーバーから送信されるプレイヤー座標情報（FactionsやPvPサーバー向け）のWebhookメッセージをDiscordで受信し、ローカルまたはリモートの **LMStudio** (AI) と連携して戦術分析（脅威、近接状況、瀕死プレイヤーの検知など）を自動で行うDiscord Botです。

---

## 🛠️ 機能特徴

1. **リアルタイム戦術解析**:
   - Webhook等で送信された「フレンド」と「敵」の座標レポートを自動検知。
   - 同一ディメンション（Overworld等）での味方と敵の距離を自動で計算。
   - HPが低下している味方の検出。
2. **LMStudio 連携**:
   - LMStudioのOpenAI互換APIを呼び出し、AIによる日本語の戦術要約・推奨行動を出力。
3. **柔軟なトリガー**:
   - 指定したチャンネルのWebhookメッセージを監視。
   - 通常ユーザーが `--- Player Report` から始まるレポートを直接貼り付けた場合も自動で解析。
4. **ステータス確認コマンド**:
   - `!status` コマンドで、Bot自身の接続状態やLMStudioとの通信状態、現在の設定値を確認可能。

---

## 📂 プロジェクトのファイル構成

- [bot.py](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/bot.py): Botのメインプログラム。メッセージ受信、座標パース、距離計算、結果送信を担当。
- [lmstudio_client.py](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/lmstudio_client.py): LMStudio APIとの通信を行うクライアントモジュール。
- [mock_lmstudio.py](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/mock_lmstudio.py): ローカル検証用のモックAPIサーバー。
- [.env](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/.env): ボットトークンや各種パラメータを設定する環境変数ファイル。
- [requirements.txt](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/requirements.txt): 必要なPythonライブラリ一覧。
- [Dockerfile](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/Dockerfile) / [docker-compose.yml](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/docker-compose.yml): Dockerデプロイ用構成ファイル。
- [discord-bot.service](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/discord-bot.service): Linuxサーバー用のSystemdサービス設定ファイル。

---

## 🌐 サーバーへのデプロイとネットワーク設定

本プログラムを別のサーバー（VPSや専用サーバーなど）で稼働させる場合、LMStudioが稼働するPCとの接続設定が必要です。構成に合わせて以下の設定を行ってください。

### パターンA：BotサーバーとLMStudioが同じサーバー上にある場合
- `.env` の `LMSTUDIO_API_URL` はデフォルトの `http://localhost:1234/v1` のままで動作します。

### パターンB：Botは外部サーバー(VPS)、LMStudioは手元のPC(Windowsなど)にある場合
手元のPCで動作するLMStudioのAPIを、外部のBotサーバーから呼び出せるようにする必要があります。
1. **LMStudioのネットワーク設定**:
   - LMStudioの「Local Server」タブを開き、**「Accept connections from all network interfaces (0.0.0.0)」**（すべてのネットワークインターフェースからの接続を許可）のチェックをONにします。
2. **セキュアな接続の確立 (推奨)**:
   - 公開ネットワーク上でそのままポート開放を行うのはセキュリティ上危険です。以下のいずれかの方法を推奨します。
     - **Tailscale (VPN) (最も推奨)**: BotサーバーとLMStudio PCの両方にTailscaleをインストールして同一VPNに参加させます。`.env` の `LMSTUDIO_API_URL` にLMStudio PCのTailscale IP（例: `http://100.115.x.y:1234/v1`）を設定します。
     - **Cloudflare Tunnels / ngrok**: ローカルの `1234` ポートをトンネリングし、発行されたセキュアなURLを `.env` の `LMSTUDIO_API_URL` に設定します。

---

## 🚀 サーバーでの実行方法

サーバー上で動作させる場合、主に2つの方法があります。

### 方法1：Docker Compose を使用する (推奨)
サーバーに Docker および Docker Compose がインストールされている場合、最も簡単に常時稼働させることができます。

1. プロジェクトのファイルをすべてサーバーの任意のディレクトリにアップロードします。
2. サーバー上で `.env` を作成し、正しい Discord Token と LMStudio API URL を記入します。
3. 以下のコマンドを実行してビルド＆バックグラウンドで起動します。
   ```bash
   docker compose up -d --build
   ```
4. ログを確認する場合：
   ```bash
   docker compose logs -f
   ```

### 方法2：Systemd サービスとして登録する (Linux / Ubuntuなど)
仮想環境（venv）を作成して、OSのデーモンプロセスとして管理する方法です。

1. ファイルを `/home/ubuntu/discord_lmstudio_bot` にコピーします。
2. 仮想環境を作成してライブラリをインストールします。
   ```bash
   cd /home/ubuntu/discord_lmstudio_bot
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
3. 設定用ファイル `.env` を適宜編集します。
4. 付属の [discord-bot.service](file:///C:/Users/rinri/.gemini/antigravity/scratch/discord_lmstudio_bot/discord-bot.service) を `/etc/systemd/system/` にコピーします。
   ```bash
   sudo cp discord-bot.service /etc/systemd/system/
   ```
   *(※必要に応じて、ファイル内の `User` や `WorkingDirectory` などのパスをご自身の環境に合わせて変更してください。)*
5. サービスを有効化して起動します。
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable discord-bot
   sudo systemctl start discord-bot
   ```
6. 状態およびログの確認：
   ```bash
   sudo systemctl status discord-bot
   journalctl -u discord-bot -f -n 50
   ```

---

## ⚙️ ローカルでのテスト方法 (おさらい)

デプロイ前に自身のPCで動作確認をするには：
1. `pip install -r requirements.txt` で依存関係を導入。
2. テスト用モックサーバーの起動：`python mock_lmstudio.py`
3. テストランナーの実行：`python test_harness.py`
   *(すべてパスすれば `🎉 ALL TESTS PASSED SUCCESSFULLY! 🎉` が出力されます)*
