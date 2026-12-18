import json
import urllib.parse
import urllib.request

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from app.security.dependencies import current_user

router = APIRouter(prefix="/search", tags=["Legal Search"])

LEGISLATION_API = "https://api.prod.legislation.gov.au/v1/Titles"
LEGISLATION_SITE = "https://www.legislation.gov.au"


def clean_query(query: str) -> str:
    query = query.strip()
    return query[:300]


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "AssayerEnterprise/1.0",
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Legislation Register search failed: {error}",
        )


def normalise_title(item: dict) -> dict:
    title = (
        item.get("name")
        or item.get("title")
        or item.get("Name")
        or "Untitled record"
    )

    record_id = item.get("id") or item.get("Id") or ""
    record_url = item.get("url") or item.get("Url") or ""

    if not record_url and record_id:
        record_url = f"{LEGISLATION_SITE}/Details/{record_id}"

    return {
        "title": title,
        "type": item.get("type") or item.get("Type") or "Legislation",
        "status": item.get("status") or item.get("Status") or "",
        "url": record_url
        or f"{LEGISLATION_SITE}/?do=search&query={urllib.parse.quote_plus(title)}",
    }


@router.get("/legislation/results")
def legislation_results(
    q: str,
    user: dict = Depends(current_user),
):
    query = clean_query(q)

    if not query:
        return {"query": "", "results": []}

    filter_value = urllib.parse.quote(f"contains(Name,'{query}')")
    url = (
        f"{LEGISLATION_API}"
        f"?$filter={filter_value}"
        f"&$top=25"
        f"&$count=true"
    )

    data = fetch_json(url)
    raw_results = data.get("value", [])

    return {
        "query": query,
        "total_results": data.get("@odata.count", len(raw_results)),
        "results": [normalise_title(item) for item in raw_results],
        "source": "Federal Register of Legislation",
    }


@router.get("/austlii")
def austlii_search(
    q: str,
    user: dict = Depends(current_user),
):
    query = clean_query(q)

    return {
        "query": query,
        "search_url": (
            "https://www.austlii.edu.au/cgi-bin/sinosrch.cgi?"
            "method=auto&query=" + urllib.parse.quote_plus(query)
        ),
        "provider": "AustLII",
    }
