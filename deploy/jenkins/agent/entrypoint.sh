#!/bin/sh
set -eu

: "${JENKINS_URL:?JENKINS_URL must be configured}"
: "${JENKINS_AGENT_NAME:?JENKINS_AGENT_NAME must be configured}"
: "${JENKINS_AGENT_WORKDIR:=/home/jenkins/agent}"

if [ -z "${JENKINS_AGENT_SECRET:-}" ]; then
    echo "JENKINS_AGENT_SECRET is empty. Create the inbound agent in Jenkins, then set this runtime variable." >&2
    exit 1
fi

mkdir -p "$JENKINS_AGENT_WORKDIR"
agent_jar="$JENKINS_AGENT_WORKDIR/agent.jar"
downloaded=false
attempt=0
while [ "$attempt" -lt 30 ]; do
    if curl --fail --silent --show-error --location \
        "${JENKINS_URL%/}/jnlpJars/agent.jar" --output "$agent_jar"; then
        downloaded=true
        break
    fi
    attempt=$((attempt + 1))
    sleep 5
done

if [ "$downloaded" != true ]; then
    echo "Could not download the Jenkins inbound agent from JENKINS_URL after 30 attempts." >&2
    exit 1
fi

exec java -jar "$agent_jar" \
    -url "$JENKINS_URL" \
    -secret "$JENKINS_AGENT_SECRET" \
    -name "$JENKINS_AGENT_NAME" \
    -webSocket \
    -workDir "$JENKINS_AGENT_WORKDIR"
