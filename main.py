import os
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import requests

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

IMGBB_API_KEY = os.getenv("IMGBB_API_KEY", "")
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")

def detect_platform(url: str) -> str:
    u = url.lower()
    if "instagram.com" in u or "picuki" in u or "imginn" in u:
        return "Instagram"
    if "facebook.com" in u or "fb.com" in u:
        return "Facebook"
    if "twitter.com" in u or "x.com" in u:
        return "X / Twitter"
    if "linkedin.com" in u:
        return "LinkedIn"
    if "pinterest." in u:
        return "Pinterest"
    if "youtube.com" in u or "youtu.be" in u:
        return "YouTube"
    return "Web"

@app.get("/")
def home():
    return {"status": "Face Search API is running"}

@app.post("/face-search")
async def search_public_face(file: UploadFile = File(...)):
    try:
        image_bytes = await file.read()
        imgbb_res = requests.post(
            "https://api.imgbb.com/1/upload",
            params={"key": IMGBB_API_KEY, "expiration": 600},
            files={"image": image_bytes},
            timeout=15
        ).json()

        if not imgbb_res.get("success"):
            raise HTTPException(status_code=400, detail="ImgBB upload failed")

        public_image_url = imgbb_res["data"]["url"]

        yandex_data = requests.get(
            "https://serpapi.com/search",
            params={"engine": "yandex_images", "url": public_image_url, "api_key": SERPAPI_KEY},
            timeout=20
        ).json()

        lens_data = requests.get(
            "https://serpapi.com/search",
            params={"engine": "google_lens", "url": public_image_url, "api_key": SERPAPI_KEY},
            timeout=20
        ).json()

        matches = []
        seen_links = set()

        for item in yandex_data.get("image_results", [])[:12]:
            link = item.get("link")
            if link and link not in seen_links:
                seen_links.add(link)
                matches.append({
                    "platform": detect_platform(link),
                    "source": "Yandex",
                    "title": item.get("title", "Public Match"),
                    "link": link,
                    "thumbnail": item.get("thumbnail")
                })

        for item in lens_data.get("visual_matches", [])[:12]:
            link = item.get("link")
            if link and link not in seen_links:
                seen_links.add(link)
                matches.append({
                    "platform": detect_platform(link),
                    "source": "Google Lens",
                    "title": item.get("title", "Public Match"),
                    "link": link,
                    "thumbnail": item.get("thumbnail")
                })

        return {"status": "success", "total_found": len(matches), "results": matches}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
      
