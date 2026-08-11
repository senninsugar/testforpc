import re
import logging
from typing import Any, Dict, List, Optional
from duckduckgo_search import DDGS
from fastapi import FastAPI, Query, HTTPException

# ログ出力の設定（エラー原因を確認しやすくするため）
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="YouTube Shorts Search API",
    description="DuckDuckGoを使用してYouTube Shortsを検索し、IDとサムネイル画像も含めて返すAPI",
    version="1.1.1",
)


def extract_video_id(url: str) -> Optional[str]:
    """URLからYouTubeの動画ID（11桁）を抽出する"""
    if not url:
        return None
    pattern = r"(?:v=|\/shorts\/|\/embed\/|youtu\.be\/)([a-zA-Z0-9_-]{11})"
    match = re.search(pattern, url)
    return match.group(1) if match else None


def search_youtube_shorts(
    keywords: str, max_results: int = 5
) -> List[Dict[str, Any]]:
    """DuckDuckGoで検索し、動画ID・サムネイルURLを含めた辞書リストを作成"""
    query = f"site:youtube.com/shorts {keywords}"
    results = []

    try:
        # DDGSのインスタンス化
        with DDGS() as ddgs:
            # text検索の実行
            search_results = ddgs.text(query, max_results=max_results)
            
            # 結果が取得できた場合のみ処理
            if search_results:
                for r in search_results:
                    # バージョンによって href または link / url に入っている場合があるため安全に取得
                    link = r.get("href") or r.get("link") or r.get("url") or ""
                    title = r.get("title", "")
                    snippet = r.get("body") or r.get("snippet") or ""

                    video_id = extract_video_id(link)

                    thumbnail_url = (
                        f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
                        if video_id
                        else None
                    )

                    results.append(
                        {
                            "title": title,
                            "link": link,
                            "video_id": video_id,
                            "thumbnail": thumbnail_url,
                            "snippet": snippet,
                        }
                    )
    except Exception as e:
        logger.error(f"DuckDuckGo search error: {e}")
        # エラー発生時は空配列を返すか、必要に応じて例外を再度スロー
        raise HTTPException(
            status_code=500,
            detail=f"検索処理中にエラーが発生しました: {str(e)}"
        )

    return results


@app.get("/api/search")
def search_shorts(
    q: str = Query(..., description="検索キーワード (例: 料理, 猫)"),
    max_results: int = Query(5, ge=1, le=20, description="取得件数 (1〜20)"),
):
    """YouTube Shortsを検索して動画ID・サムネイルURLを含めて返すAPI"""
    results = search_youtube_shorts(keywords=q, max_results=max_results)
    return {
        "status": "success",
        "query": q,
        "count": len(results),
        "results": results,
    }
