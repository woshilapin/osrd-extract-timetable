import inquirer
import requests

from choose_timetable.scenario import timetable_infra_from_scenario
from choose_timetable.stdcm import timetable_infra_from_stdcm_search_environment


def choose_timetable(session: requests.Session, api_url: str) -> tuple[int, int]:
    questions = [
        inquirer.List(
            "timetable_selection_method",
            message="Select the method to find the timetable from which train should be extracted",
            choices=[
                ("From STDCM search environment", "stdcm"),
                ("From a specific scenario", "scenario"),
            ],
        ),
    ]
    answers: dict[str, str] | None = inquirer.prompt(questions)
    assert (
        answers is not None
        and "timetable_selection_method" in answers
        and (answers["timetable_selection_method"] in ["stdcm", "scenario"])
    ), "failed to gather information about the timetable's selection method"
    timetable_id: str | None = None
    infra_id: str | None = None
    match answers["timetable_selection_method"]:
        case "stdcm":
            timetable_id, infra_id = timetable_infra_from_stdcm_search_environment(
                session, api_url
            )
        case "scenario":
            timetable_id, infra_id = timetable_infra_from_scenario(session, api_url)
    assert isinstance(timetable_id, int) and isinstance(infra_id, int), (
        "failed to find the timetable and infra"
    )
    return timetable_id, infra_id
