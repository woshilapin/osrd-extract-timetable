#!/usr/bin/env python

from inquirer.questions import json
from termcolor import colored
import collections.abc
import datetime
import inquirer
import os
import requests

from choose_env import choose_env
from choose_timetable import choose_timetable

gateway_token = os.getenv("GATEWAY_TOKEN")
session = requests.Session()
session.cookies = requests.utils.add_dict_to_cookiejar(
    session.cookies, dict(gateway=gateway_token)
)


api_url: str = choose_env(session)
timetable_id, infra_id = choose_timetable(session, api_url)
print(
    colored("✨", "yellow"),
    f"Extraction from timetable '{timetable_id}' with infra '{infra_id}'",
)


def validate_date(s: str) -> bool:
    try:
        datetime.date.fromisoformat(s)
        return True
    except:
        return False


questions = [
    inquirer.List(
        "extraction_method",
        message="Select the method to extract trains",
        choices=[("Train names", "from_train_names")],
    ),
    inquirer.Editor(
        "train_names",
        message="List all the train names you want to extract (one per line)",
        ignore=lambda answers: answers["extraction_method"] != "from_train_names",
    ),
    inquirer.Text(
        "extraction_date",
        message="Give the date of the trains to extract (YYYY-MM-DD)",
        validate=lambda _, answer: validate_date(answer),
    ),
    inquirer.List(
        "to_method",
        message="Select what you want to do with those trains",
        choices=[
            ("Create a new scenario", "scenario"),
            ("Export a JSON timetable", "json"),
        ],
    ),
    inquirer.Text(
        "project_name",
        message="Project's name to extract to",
        default=os.environ.get("USER"),
        ignore=lambda answers: answers["to_method"] != "scenario",
    ),
    inquirer.Text(
        "study_name",
        message="Study's name to extract to",
        default="debug",
        ignore=lambda answers: answers["to_method"] != "scenario",
    ),
    inquirer.Text(
        "scenario_name",
        message="Scenario's name to extract to",
        default=datetime.datetime.now().date(),
        ignore=lambda answers: answers["to_method"] != "scenario",
    ),
    inquirer.Path(
        "to_path",
        message="Give the path of the JSON timetable to export",
        path_type=inquirer.Path.FILE,
        ignore=lambda answers: answers["to_method"] != "json",
    ),
]
answers: dict[str, str] = inquirer.prompt(questions)


def extract_from_train_names(
    train_names: list[str],
) -> collections.abc.Generator[dict[str, str], None, None]:
    for train_name in train_names:
        search_body = {
            "object": "trainschedule",
            "query": [
                "and",
                ["=", ["timetable_id"], timetable_id],
                ["=", ["train_name"], train_name.strip()],
            ],
        }
        train_schedules = session.post(f"{api_url}/search", json=search_body).json()
        print(
            colored("🔎", "blue"),
            f"{len(train_schedules)} found in the timetable",
        )
        extract_date = datetime.date.fromisoformat(answers["extraction_date"])
        train_schedules = [
            train_schedule
            for train_schedule in train_schedules
            if datetime.datetime.fromisoformat(train_schedule.get("start_time")).date()
            == extract_date
        ]
        for train_schedule in train_schedules:
            train_schedule.pop("id")
            train_schedule.pop("timetable_id")
            match train_schedule.get("comfort"):
                case 0:
                    train_schedule.update({"comfort": "STANDARD"})
                case 1:
                    train_schedule.update({"comfort": "AIR_CONDITIONING"})
                case 2:
                    train_schedule.update({"comfort": "HEATING"})
                case _:
                    print(
                        colored("❌", "red"),
                        f"unknown comfort value, ignoring the train '{train_name}'",
                    )
                    continue
            match train_schedule.get("constraint_distribution"):
                case 0:
                    train_schedule.update({"constraint_distribution": "STANDARD"})
                case 1:
                    train_schedule.update({"constraint_distribution": "MARECO"})
                case _:
                    print(
                        colored("❌", "red"),
                        f"unknown constraint_distribution value, ignoring the train '{train_name}'",
                    )
                    continue
            yield train_schedule
    return


match answers["extraction_method"]:
    case "from_train_names":
        train_schedules = extract_from_train_names(answers["train_names"].splitlines())


def create_project(project_name: str) -> tuple[str, dict[str, str]]:
    search_body = {"object": "project", "query": ["=", ["name"], project_name]}
    projects = session.post(f"{api_url}/search", json=search_body).json()
    if len(projects) > 0:
        project = projects[0]
        print(
            colored("🔎", "blue"),
            f"Project '{project_name}' already exists",
        )
    else:
        project_body = {
            "budget": 0,
            "description": "",
            "funders": "",
            "image": None,
            "name": project_name,
            "objectives": "",
            "tags": [],
        }
        project = session.post(f"{api_url}/projects", json=project_body).json()
        print(
            colored("💾", "green"),
            f"Project '{project_name}' created",
        )

    project_id = project.get("id")
    return project_id, project


def create_study(project_id: str, study_name: str) -> tuple[str, dict[str, str]]:
    search_body = {
        "object": "study",
        "query": [
            "and",
            ["=", ["project_id"], project_id],
            ["search", ["name"], study_name],
        ],
    }
    studies = session.post(f"{api_url}/search", json=search_body).json()
    if len(studies) > 0:
        study = studies[0]
        print(
            colored("🔎", "blue"),
            f"Study '{study_name}' already exists",
        )
    else:
        study_body = {
            "actual_end_date": None,
            "budget": 0,
            "business_code": "",
            "description": "",
            "expected_end_date": None,
            "name": study_name,
            "service_code": "",
            "start_date": None,
            "state": "started",
            "study_type": "",
            "tags": [],
        }
        study = session.post(
            f"{api_url}/projects/{project_id}/studies",
            json=study_body,
        ).json()
        print(
            colored("💾", "green"),
            f"Study '{study_name}' created",
        )

    study_id = study.get("id")
    return study_id, study


def create_scenario(
    project_id: str, study_id: str, scenario_name: str
) -> tuple[str, dict[str, str]]:
    timetable = session.post(f"{api_url}/timetable").json()
    new_timetable_id = timetable.get("timetable_id")
    scenario_body = {
        "description": "",
        "electrical_profile_set_id": 2,
        "infra_id": infra_id,
        "name": scenario_name,
        "tags": [],
        "timetable_id": new_timetable_id,
    }
    scenario = session.post(
        f"{api_url}/projects/{project_id}/studies/{study_id}/scenarios",
        json=scenario_body,
    ).json()
    print(
        colored("💾", "green"),
        f"Scenario '{scenario_name}' created",
    )

    scenario_id = scenario.get("id")
    return scenario_id, scenario


def to_scenario(train_schedules: list[dict[str, str]]):
    to_project_name = answers["project_name"]
    to_study_name = answers["study_name"]
    to_scenario_name = answers["scenario_name"]

    project_id, _ = create_project(to_project_name)
    study_id, _ = create_study(project_id, to_study_name)
    _, scenario = create_scenario(project_id, study_id, to_scenario_name)
    timetable_id = scenario["timetable_id"]

    created = session.post(
        f"{api_url}/timetable/{timetable_id}/train_schedules",
        json=train_schedules,
    ).json()
    print(
        colored("📤", "green"),
        f"{len(created)} train schedules exported to the new timetable",
    )


def to_json(train_schedules: list[dict[str, str]]):
    path = answers["to_path"]
    with open(path, "w") as f:
        json.dump({"train_schedules": train_schedules, "paced_trains": []}, f)


train_schedules = list(train_schedules)
match answers["to_method"]:
    case "scenario":
        to_scenario(train_schedules)
    case "json":
        to_json(train_schedules)
