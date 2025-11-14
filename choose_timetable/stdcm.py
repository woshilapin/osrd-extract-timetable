import requests


def timetable_infra_from_stdcm_search_environment(
    session: requests.Session, api_url: str
) -> tuple[int, int]:
    search_environment = session.get(f"{api_url}/stdcm/search_environment").json()
    timetable_id: int = search_environment.get("timetable_id")
    infra_id: int = search_environment.get("infra_id")
    return timetable_id, infra_id
