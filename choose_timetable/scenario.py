import collections.abc

import inquirer
import requests


def timetable_infra_from_scenario(
    session: requests.Session,
    api_url: str,
) -> tuple[int, int]:
    def list_projects(
        session: requests.Session,
        api_url: str,
    ) -> collections.abc.Generator[tuple[str, int], None, None]:
        page = 1
        page_count = 2
        while page < page_count:
            projects = session.get(f"{api_url}/projects?page={page}").json()
            page = projects.get("current")
            page_count = projects.get("page_count")
            for project in projects.get("results"):
                project_name: str = project.get("name")
                project_id: int = project.get("id")
                yield (project_name, project_id)
        return

    def list_studies(
        session: requests.Session,
        api_url: str,
        project_id: int,
    ) -> collections.abc.Generator[tuple[str, int], None, None]:
        page = 1
        page_count = 2
        while page < page_count:
            studies = session.get(
                f"{api_url}/projects/{project_id}/studies?page={page}"
            ).json()
            page = studies.get("current")
            page_count = studies.get("page_count")
            for study in studies.get("results"):
                study_name: str = study.get("name")
                study_id: int = study.get("id")
                yield (study_name, study_id)
        return

    def list_scenarios(
        session: requests.Session,
        api_url: str,
        project_id: int,
        study_id: int,
    ) -> collections.abc.Generator[tuple[str, int], None, None]:
        page = 1
        page_count = 2
        while page < page_count:
            scenarios = session.get(
                f"{api_url}/projects/{project_id}/studies/{study_id}/scenarios?page={page}"
            ).json()
            page = scenarios.get("current")
            page_count = scenarios.get("page_count")
            for scenario in scenarios.get("results"):
                scenario_name: str = scenario.get("name")
                scenario_id: int = scenario.get("id")
                yield (scenario_name, scenario_id)
        return

    questions = [
        inquirer.List(
            "project_id",
            message="Select the project where are the trains to extract",
            choices=lambda _: list(list_projects(session, api_url)),
        ),
        inquirer.List(
            "study_id",
            message="Select the study where are the trains to extract",
            choices=lambda answers: list(
                list_studies(session, api_url, int(answers["project_id"]))
            ),
        ),
        inquirer.List(
            "scenario_id",
            message="Select the scenario where are the trains to extract",
            choices=lambda answers: list(
                list_scenarios(
                    session,
                    api_url,
                    int(answers["project_id"]),
                    int(answers["study_id"]),
                )
            ),
        ),
    ]
    answers: dict[str, str] | None = inquirer.prompt(questions)
    assert (
        answers is not None
        and "project_id" in answers
        and "study_id" in answers
        and "scenario_id" in answers
    ), "failed to gather information about project, study and scenario"
    project_id: int = int(answers["project_id"])
    study_id: int = int(answers["study_id"])
    scenario_id: int = int(answers["scenario_id"])
    scenario = session.get(
        f"{api_url}/projects/{project_id}/studies/{study_id}/scenarios/{scenario_id}"
    ).json()
    timetable_id: int = scenario.get("timetable_id")
    infra_id: int = scenario.get("infra_id")
    return timetable_id, infra_id
