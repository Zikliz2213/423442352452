"""
Music search and streaming routes
"""
from fastapi import APIRouter, Query, HTTPException, Request
from fastapi.responses import RedirectResponse, StreamingResponse
import httpx
import logging

import soundcloud

logger = logging.getLogger("music")
router = APIRouter(prefix="/api", tags=["music"])


def _sc_http_error(e: httpx.HTTPStatusError) -> HTTPException:
    logger.warning("SoundCloud HTTP %s for %s", e.response.status_code, e.request.url)
    return HTTPException(status_code=502, detail="SoundCloud API error")


@router.get("/search")
async def search_tracks(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Search SoundCloud tracks"""
    try:
        result = await soundcloud.search_tracks(q, limit, offset)
        return result
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trending")
async def get_trending(
    genre: str = Query("all-music", description="Genre slug"),
    limit: int = Query(20, ge=1, le=100),
):
    """Get trending tracks"""
    try:
        tracks = await soundcloud.get_trending(genre, limit)
        return {"tracks": tracks}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search/albums")
async def search_albums(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """Search SoundCloud albums/playlists"""
    try:
        return await soundcloud.search_albums(q, limit, offset)
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/albums/featured")
async def featured_albums(limit: int = Query(16, ge=1, le=50)):
    """Featured albums for discover page"""
    try:
        albums = await soundcloud.get_featured_albums(limit)
        return {"albums": albums}
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/albums/{album_id}")
async def get_album(album_id: int):
    """Get album/playlist with tracks"""
    try:
        return await soundcloud.get_album(album_id)
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stream/{track_id}")
async def get_stream_url(track_id: int):
    """Get stream URL for a track"""
    try:
        url = await soundcloud.get_stream_url(track_id)
        if not url:
            raise HTTPException(status_code=404, detail="Stream not available")
        return {"stream_url": url}
    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stream/{track_id}/play")
async def play_stream(track_id: int, request: Request):
    """Proxy audio stream through our server to bypass geo-restrictions."""
    try:
        url = await soundcloud.get_stream_url(track_id)
        if not url:
            raise HTTPException(status_code=404, detail="Stream not available")

        # Forward Range header if present (needed for seeking)
        headers = {}
        range_header = request.headers.get("range")
        if range_header:
            headers["Range"] = range_header

        # Stream the audio from SoundCloud through our server
        client = httpx.AsyncClient(
            headers={**soundcloud.HEADERS, **headers},
            follow_redirects=True,
            timeout=30,
        )
        sc_response = await client.send(
            client.build_request("GET", url, headers=headers),
            stream=True,
        )

        # Pass through relevant headers
        response_headers = {
            "Content-Type": sc_response.headers.get("content-type", "audio/mpeg"),
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-cache",
        }
        if "content-length" in sc_response.headers:
            response_headers["Content-Length"] = sc_response.headers["content-length"]
        if "content-range" in sc_response.headers:
            response_headers["Content-Range"] = sc_response.headers["content-range"]

        status_code = sc_response.status_code

        async def stream_generator():
            try:
                async for chunk in sc_response.aiter_bytes(chunk_size=32768):
                    yield chunk
            finally:
                await sc_response.aclose()
                await client.aclose()

        return StreamingResponse(
            stream_generator(),
            status_code=status_code,
            headers=response_headers,
        )

    except HTTPException:
        raise
    except httpx.HTTPStatusError as e:
        raise _sc_http_error(e)
    except Exception as e:
        logger.error("Stream proxy error for track %s: %s", track_id, e)
        raise HTTPException(status_code=500, detail=str(e))
