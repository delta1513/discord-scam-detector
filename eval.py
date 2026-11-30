import os
import sys
from time import sleep
import logging
import pandas
from pandas import DataFrame
import requests
from requests import Response
import mlflow

ACCOUNT_ID: str | None = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
AUTH_TOKEN: str | None = os.environ.get("CLOUDFLARE_AUTH_TOKEN")

logging.basicConfig(
    level=logging.DEBUG,
    stream=sys.stdout,
    format="%(asctime)s [%(levelname)s] - %(message)s",
)

def get_text_from_file(file_name: str) -> str:
    with open(file_name, 'r') as f:
        return f.read()

STATE_PREFIX: str = get_text_from_file("state_prefix.md")
QUESTION: str = get_text_from_file("question.md")


def run_classification(payload: dict) -> dict:
    attempts = 0
    request_success = False

    while not request_success:
        response: Response = requests.post(
            f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT_ID}/ai/run/@cf/cloudflare/clef-flash",
            headers={"Authorization": f"Bearer {AUTH_TOKEN}"},
            json=payload,
            timeout=30
        )

        attempts += 1
        if request_success := response.status_code == 200:
            response_json = response.json()
            request_success &= response_json["success"]

        if not request_success:
            logging.error(
                "Received HTTP %s from cloudflare with response %s",
                response.status_code,
                response.text,
            )

            if attempts > 3:
                logging.critical("Failed to call clef. Quitting...")
                sys.exit(1)

            logging.info("Retrying request. Attempt number: %s", attempts + 1)
            sleep(2**attempts)
    
    return response_json


def predict_fn(message: str) -> bool:
    payload = {
        "model": "clef-flash",
        "state": f"{STATE_PREFIX}{message}",
        "questions": {
            "scam": {
                "type": "noul",
                "instructions": f"{QUESTION}",
            },
        },
    }

    logging.debug("Sending payload to classifier: %s", payload)

    response_json: dict = run_classification(payload)

    logging.debug(
        "Prediction function returned with %s", 
        response_json["result"]["answers"]["scam"]["noul"]
        )
    logging.debug(
        "API input tokens: %s\nAPI output tokens: %s",
        response_json["result"]["usage"]["input_tokens"],
        response_json["result"]["usage"]["output_tokens"]
    )

    return response_json["result"]["answers"]["scam"]["noul"] > 0.5


def run_eval() -> None:
    dataset: DataFrame = pandas.read_csv("dataset.csv", index_col="id")
    dataset["prediction"] = [int(predict_fn(m)) for m in dataset["message"]]

    results = mlflow.models.evaluate(
        model=None,
        data=dataset,
        targets="is_scam",
        predictions="prediction",
        model_type="classifier",
        evaluator_config={"log_model_explainability": False, "pos_label": 1}
    )

    failures = dataset[dataset["prediction"] != dataset["is_scam"]]
    for id, row in failures.iterrows():
        logging.info(
            "Model failed to predict on sample ID %s. Predicted: %s but Answer was %s.",
            id, row["prediction"], row["is_scam"]
        )
    
    logging.info("Confusion matrix metrics: %s", results.metrics)


if __name__ == "__main__":
    run_eval()