# The image for your container tasks (ConveyorContainerOperatorV2).
# `conveyor build` builds it from this folder and pushes it to Conveyor;
# it is NOT the image Airflow itself runs in.
FROM python:3.12-slim

WORKDIR /app
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ .

ENTRYPOINT ["python"]
