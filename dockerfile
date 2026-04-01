from python:3.13.11

label maintainer = "HollowWonder" \
    source = "https://github.com/HollowWonder/hh-job-tracker.git"

workdir /app

copy . .

run pip install --upgrade --root-user-action=ignore pip && \
    pip install --root-user-action=ignore -r requirements.txt