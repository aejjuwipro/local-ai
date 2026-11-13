pipeline {
    agent { label 'python-3.13-docker' }

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout(true)
        buildDiscarder(logRotator(numToKeepStr: '30', artifactNumToKeepStr: '15'))
    }

    environment {
        PIP_DISABLE_PIP_VERSION_CHECK = '1'
        PIP_NO_INPUT = '1'
        DOCKER_HOST = 'tcp://docker:2376'
        DOCKER_TLS_VERIFY = '1'
        DOCKER_CERT_PATH = '/certs/client'
    }

    stages {
        stage('Checkout') {
            steps { checkout scm }
        }

        stage('Python quality and tests') {
            steps {
                sh '''
                    set -eu
                    mkdir -p reports
                    python -m venv .venv-ci
                    .venv-ci/bin/python -m pip install -r requirements-dev.txt
                    .venv-ci/bin/python -m compileall -q app scripts mcp-servers/restricted-dev/server.py
                    .venv-ci/bin/ruff check app tests scripts mcp-servers/restricted-dev/server.py
                    .venv-ci/bin/pytest -q \\
                      --cov=app \\
                      --cov-report=term-missing \\
                      --cov-report=xml:reports/coverage.xml \\
                      --junitxml=reports/junit.xml
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/junit.xml'
                    archiveArtifacts allowEmptyArchive: true, artifacts: 'reports/**', fingerprint: true
                }
            }
        }

        stage('Build API image') {
            steps {
                sh '''
                    set -eu
                    docker build --pull -t "local-ai-api:ci-${BUILD_NUMBER}" .
                    docker image inspect "local-ai-api:ci-${BUILD_NUMBER}" >/dev/null
                '''
            }
        }

        stage('Publish version tag') {
            when { buildingTag() }
            steps {
                script {
                    def releaseTag = env.TAG_NAME ?: ''
                    if (!(releaseTag ==~ /v[0-9]+\.[0-9]+\.[0-9]+([-.][A-Za-z0-9.-]+)?/)) {
                        error('Release tag must use vMAJOR.MINOR.PATCH, optionally followed by a prerelease/build suffix.')
                    }
                    if (!env.CONTAINER_IMAGE?.trim()) {
                        error('Set CONTAINER_IMAGE in the Jenkins folder/job environment before publishing a release.')
                    }
                    if (!env.CONTAINER_REGISTRY?.trim()) {
                        error('Set CONTAINER_REGISTRY in Jenkins before publishing a release.')
                    }

                    def image = "${env.CONTAINER_IMAGE}:${releaseTag}"
                    def credentialsId = env.CONTAINER_REGISTRY_CREDENTIALS_ID ?: 'container-registry'
                    withCredentials([usernamePassword(
                        credentialsId: credentialsId,
                        usernameVariable: 'REGISTRY_USERNAME',
                        passwordVariable: 'REGISTRY_PASSWORD'
                    )]) {
                        withEnv(["RELEASE_IMAGE=${image}"]) {
                            sh '''
                                set +x
                                set -eu
                                export DOCKER_CONFIG="$WORKSPACE/.docker-config"
                                mkdir -p "$DOCKER_CONFIG"
                                trap 'docker logout "$CONTAINER_REGISTRY" >/dev/null 2>&1 || true; rm -rf "$DOCKER_CONFIG"' EXIT
                                printf '%s' "$REGISTRY_PASSWORD" | docker login "$CONTAINER_REGISTRY" \\
                                  --username "$REGISTRY_USERNAME" --password-stdin
                                docker tag "local-ai-api:ci-${BUILD_NUMBER}" "$RELEASE_IMAGE"
                                docker push "$RELEASE_IMAGE"
                                docker logout "$CONTAINER_REGISTRY"
                            '''
                        }
                    }
                }
            }
        }
    }

    post {
        always {
            sh '''
                set +e
                docker image rm "local-ai-api:ci-${BUILD_NUMBER}" >/dev/null 2>&1
            '''
            deleteDir()
        }
    }
}
