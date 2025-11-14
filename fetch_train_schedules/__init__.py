import requests
import datetime
import inquirer
import collections.abc


def fetch_train_schedules(
    session: requests.Session, api_url: str, timetable_id: int
) -> list[dict[str, str]]:
    def fetch_all_train_schedules(
        session: requests.Session,
        api_url: str,
        timetable_id: int,
    ) -> collections.abc.Generator[dict[str, str], None, None]:
        page = 1
        page_count = 1
        while page is not None and page <= page_count:
            train_schedules = session.get(
                f"{api_url}/timetable/{timetable_id}/train_schedules?page={page}"
            ).json()
            page = train_schedules.get("next")
            page_count = train_schedules.get("page_count")
            for train_schedule in train_schedules.get("results"):
                train_schedule.pop("id")
                train_schedule.pop("timetable_id")
                yield train_schedule

    def validate_date(s: str) -> bool:
        try:
            datetime.date.fromisoformat(s)
            return True
        except:
            return False

    questions = [
        inquirer.Checkbox(
            "filters",
            message="Which filters should be applied on the timetable's trains?",
            choices=[("Start date", "start_date"), ("Train names", "train_names")],
        ),
        inquirer.Text(
            "start_date",
            message="Give the starting date of the trains to extract (YYYY-MM-DD)",
            validate=lambda _, answer: validate_date(answer),
            ignore=lambda answers: "start_date" not in answers["filters"],
        ),
        inquirer.Editor(
            "train_names",
            message="List all the train names you want to extract (one per line)",
            ignore=lambda answers: "train_names" not in answers["filters"],
        ),
    ]
    answers: dict[str, str] | None = inquirer.prompt(questions)
    assert (
        answers is not None
        and "filters" in answers
        and isinstance(answers["filters"], list)
    ), "failed to build the filters for trains"
    train_schedules = fetch_all_train_schedules(session, api_url, timetable_id)
    for filter in answers["filters"]:
        match filter:
            case "start_date":
                assert "start_date" in answers, (
                    "missing the start date for train filtering"
                )
                start_date = answers["start_date"]
                train_schedules = (
                    train_schedule
                    for train_schedule in train_schedules
                    if datetime.datetime.fromisoformat(
                        train_schedule.get("start_time")
                    ).date()
                    == start_date
                )

            case "train_names":
                assert "train_names" in answers, (
                    "missing the list of train names for train filtering"
                )
                train_names = answers["train_names"].splitlines()
                train_schedules = (
                    train_schedule
                    for train_schedule in train_schedules
                    if train_schedule.get("name") in train_names
                )

    return list(train_schedules)
