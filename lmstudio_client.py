import os
import logging
from openai import AsyncOpenAI
import openai

logger = logging.getLogger(__name__)

class LMStudioClient:
    """
    Client for interacting with local LMStudio server using OpenAI-compatible API.
    """
    def __init__(self, base_url: str, model: str, system_prompt: str):
        self.client = AsyncOpenAI(
            base_url=base_url,
            api_key="lm-studio"  # Dummy key required by OpenAI client
        )
        self.model = model
        self.system_prompt = system_prompt

    async def analyze_report(self, raw_report: str, proximity_alerts: str = "") -> str:
        """
        Sends the Minecraft player report and pre-calculated alerts to LMStudio.
        Returns the tactical analysis output.
        """
        user_content = f"【生レポートデータ】\n{raw_report}\n"
        if proximity_alerts:
            user_content += f"\n【システムによる追加データ（接近情報）】\n{proximity_alerts}\n"
        
        try:
            logger.info("Sending prompt to LMStudio...")
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_content}
                ],
                temperature=0.3,  # Low temperature for stable structure
                timeout=45.0      # Set reasonable timeout
            )
            return response.choices[0].message.content
        except openai.APIConnectionError as e:
            logger.error(f"Failed to connect to LMStudio: {e}")
            raise RuntimeError(
                "LMStudioサーバーへの接続に失敗しました。\n"
                f"- LMStudioのローカルサーバー (API URL: `{self.client.base_url}`) が起動しているか確認してください。\n"
                "- サーバー起動後、モデルが正しくロードされているか確認してください。"
            )
        except openai.APITimeoutError as e:
            logger.error(f"LMStudio request timed out: {e}")
            raise RuntimeError("LMStudioからの応答がタイムアウトしました。モデルのサイズが大きすぎるか、PCの処理負荷が高い可能性があります。")
        except Exception as e:
            logger.error(f"Error during LMStudio analysis: {e}")
            raise RuntimeError(f"LMStudioとの通信中にエラーが発生しました: {e}")
