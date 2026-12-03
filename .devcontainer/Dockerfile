FROM mcr.microsoft.com/devcontainers/python:3.13-bookworm

# Remove Yarn repo with expired GPG key
RUN rm -f /etc/apt/sources.list.d/yarn.list

RUN apt-get update && export DEBIAN_FRONTEND=noninteractive \
    && apt-get -y install --no-install-recommends jq \
    && rm -rf /var/lib/apt/lists/*

# Conveyor CLI (https://docs.conveyordata.com/get-started/installation/)
RUN curl -fsSL https://app.conveyordata.com/api/info/cli/location/linux/$(dpkg --print-architecture) -o /tmp/conveyor.tar.gz \
    && tar -xzf /tmp/conveyor.tar.gz -C /tmp \
    && install -m 755 /tmp/bin/linux/$(dpkg --print-architecture)/conveyor /usr/local/bin/conveyor \
    && rm -rf /tmp/conveyor.tar.gz /tmp/bin

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

WORKDIR /app

COPY . .

# A local Airflow (same version as Conveyor) for autocompletion and linting.
# Your DAGs run on Conveyor, not here.
RUN uv sync --frozen
ENV PATH="/app/.venv/bin:$PATH"
# Temp dir for the conveyor CLI (see remoteEnv.TMPDIR in devcontainer.json)
RUN mkdir -p /home/vscode/.cache/tmp && chown -R vscode:vscode /home/vscode/.cache
# Shell alias for the vscode user
RUN echo "alias ll='ls -lh'" >> /home/vscode/.bashrc
