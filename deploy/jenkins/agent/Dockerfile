FROM docker:29-cli AS docker-cli

FROM python:3.13-slim-trixie

ENV DEBIAN_FRONTEND=noninteractive \
    JENKINS_AGENT_WORKDIR=/home/jenkins/agent

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 jenkins \
    && useradd --uid 10001 --gid jenkins --create-home --shell /usr/sbin/nologin jenkins \
    && install -d -o jenkins -g jenkins "$JENKINS_AGENT_WORKDIR"

COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --chmod=755 entrypoint.sh /usr/local/bin/jenkins-agent-entrypoint

USER jenkins
WORKDIR /home/jenkins/agent

ENTRYPOINT ["/usr/local/bin/jenkins-agent-entrypoint"]
