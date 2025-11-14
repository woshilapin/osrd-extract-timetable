import inquirer
from inquirer.errors import ValidationError
import requests


def choose_env(session: requests.Session) -> str:
    def validate_url(url: str) -> bool:
        try:
            _ = session.get(url)
            return True
        except Exception as _e:
            raise ValidationError(
                url,
                "Can't connect to the API. Did you set up 'GATEWAY_TOKEN' and 'REQUESTS_CA_BUNDLE'?",
            )

    questions = [
        inquirer.List(
            "url",
            message="Choose from which environment to extract trains",
            choices=[
                ("prd", "https://osrd.reseau.sncf.fr/api"),
                ("rec", "https://rec-osrd.reseau.sncf.fr/api"),
                ("dev", "https://dev-osrd.reseau.sncf.fr/api"),
                ("local", "http://localhost:4000/api"),
            ],
            validate=lambda _, answer: validate_url(answer),
        ),
    ]
    answers: dict[str, str] = inquirer.prompt(questions)
    return answers["url"]
