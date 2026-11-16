FROM golang:1.24-alpine AS build
ARG SERVICE=ai-orchestrator
WORKDIR /src
COPY go.mod ./
COPY . .
RUN test -z "$(gofmt -l .)" \
    && go test ./... \
    && CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/service ./cmd/${SERVICE}

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/service /service
USER nonroot:nonroot
EXPOSE 8081
ENTRYPOINT ["/service"]
