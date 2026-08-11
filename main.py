import re
import logging
from typing import Any, Dict, List, Optional
from googlesearch import search
from fastapi import FastAPI, Query, HTTPException

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="YouTube Shorts Search API (Google版)",
    description="Google検索を使用してYouTube Shortsを検索するAPI",
    version="1.2.0",
)


def extract_video_id(url: str) -> Optional[str]:
    """URLからYouTubeの動画ID（11桁）を抽出する"""
    if not url:
        return None
    pattern = r"(?:v=|\/shorts\/|\/embed\/|youtu\.be\/)([a-zA-Z0-9_-]{11})"
    match = re.search(pattern, url)
    return match.group(1) if match else None


def search_youtube_shorts_google(
    keywords: str, max_results: int = 5
) -> List[Dict[str, Any]]:
    query = f"site:youtube.com/shorts {keywords}"
    results = []

    try:
        # advanced=True にすることで title や description も取得可能
        search_results = search(
            query, num_results=max_results, lang="ja", advanced=True
        )

        for r in search_results:
            link = r.url
            video_id = extract_video_id(link)

            thumbnail_url = (
                f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
                if video_id
                else None
            )

            results.append(
                {
                    "title": r.title,
                    "link": link,
                    "video_id": video_id,
                    "thumbnail": thumbnail_url,
                    "snippet": r.description,
                }
            )

    except Exception as e:
        logger.error(f"Google search error: {e}")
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
    results = search_youtube_shorts_google(keywords=q, max_results=max_results)
    return {
        "status": "success",
        "engine": "google",
        "query": q,
        "count": len(results),
        "results": results,
    }
