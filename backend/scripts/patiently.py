"""Scripts make many Bedrock calls, so they wait out throttling. The app itself does not."""

import time

from botocore.exceptions import ClientError


def patiently(call):
    for wait in (2, 5, 10, 20, 40, 60, 60):
        try:
            return call()
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ThrottlingException":
                raise
            time.sleep(wait)
    return call()
