FROM rust:1-slim-bookworm AS build
WORKDIR /src
COPY Cargo.toml ./
COPY Cargo.lock ./
COPY src ./src
RUN cargo test --locked \
    && cargo build --locked --release

FROM debian:bookworm-slim
RUN useradd --system --uid 10001 --create-home app
COPY --from=build /src/target/release/coding-agent /usr/local/bin/coding-agent
USER 10001:10001
EXPOSE 8082
ENTRYPOINT ["coding-agent"]
