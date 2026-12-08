from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from ..caching import file_response

router = APIRouter(prefix="/api/demographics", tags=["demographics"])

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

DEMO_FILES = {
    "us_counties": "US_county_demographics.json",
    "us_counties_under5": "US_county_under5_demographics.json",
    "us_counties_percentages": "US_county_percentages.json",
    "us_counties_obesity": "US_county_obesity.json",
    "us_counties_economy": "US_county_economy.json",
    "us_counties_fertility": "US_county_fertility.json",
    "us_counties_singles": "US_county_singles.json",
    "us_counties_wnh_women": "US_county_wnh_women.json",
    "fl_counties": "FL_county_demographics.json",
    "fl_tracts": "FL_tract_demographics.json",
    "fl_block_groups": "FL_block_group_demographics.json",
}


@router.get("/{dataset}")
async def get_demographics(dataset: str, request: Request) -> Response:
    """Serve demographics JSON files by dataset name.

    Datasets: us_counties, us_counties_under5, us_counties_percentages,
              us_counties_obesity, us_counties_economy, us_counties_fertility,
              us_counties_singles, us_counties_wnh_women, fl_counties,
              fl_tracts, fl_block_groups
    """
    filename = DEMO_FILES.get(dataset)
    if not filename:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown dataset '{dataset}'. Available: {list(DEMO_FILES.keys())}",
        )
    filepath = DATA_DIR / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"Data file not found: {filename}")
    return file_response(request, filepath)
