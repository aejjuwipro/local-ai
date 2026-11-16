use axum::{Json, Router, extract::State, http::StatusCode, routing::{get, post}};
use serde::{Deserialize, Serialize};
use std::{env, net::SocketAddr, path::Component};

#[derive(Clone)]
struct AppState;

#[derive(Deserialize)]
struct ValidateRequest {
    paths: Vec<String>,
}

#[derive(Serialize)]
struct ValidateResponse {
    accepted: Vec<String>,
    rejected: Vec<String>,
}

#[derive(Serialize)]
struct HealthResponse {
    service: &'static str,
    status: &'static str,
}

#[tokio::main]
async fn main() {
    let port = env::var("PORT").unwrap_or_else(|_| "8082".to_string());
    let app = Router::new()
        .route("/healthz", get(health))
        .route("/v1/patches/validate-paths", post(validate_paths))
        .with_state(AppState);
    let address: SocketAddr = format!("0.0.0.0:{port}").parse().expect("PORT must be a valid port");
    let listener = tokio::net::TcpListener::bind(address).await.expect("bind listener");
    axum::serve(listener, app).await.expect("serve HTTP API");
}

async fn health(State(_state): State<AppState>) -> Json<HealthResponse> {
    Json(HealthResponse { service: "coding-agent", status: "ok" })
}

async fn validate_paths(Json(input): Json<ValidateRequest>) -> Result<Json<ValidateResponse>, StatusCode> {
    if input.paths.len() > 500 {
        return Err(StatusCode::PAYLOAD_TOO_LARGE);
    }
    let mut accepted = Vec::new();
    let mut rejected = Vec::new();
    for path in input.paths {
        if is_safe_relative_path(&path) {
            accepted.push(path);
        } else {
            rejected.push(path);
        }
    }
    Ok(Json(ValidateResponse { accepted, rejected }))
}

fn is_safe_relative_path(path: &str) -> bool {
    if path.is_empty() || path.starts_with('/') || path.contains('\\') || path.contains('\0') || path.contains(':') {
        return false;
    }
    let mut has_normal_component = false;
    for component in std::path::Path::new(path).components() {
        match component {
            Component::Normal(_) => has_normal_component = true,
            _ => return false,
        }
    }
    has_normal_component
}

#[cfg(test)]
mod tests {
    use super::is_safe_relative_path;

    #[test]
    fn accepts_project_relative_paths() {
        assert!(is_safe_relative_path("apps/web-php/routes/api.php"));
    }

    #[test]
    fn rejects_absolute_and_traversal_paths() {
        assert!(!is_safe_relative_path("/etc/passwd"));
        assert!(!is_safe_relative_path("../../outside.txt"));
        assert!(!is_safe_relative_path("apps\\..\\outside.txt"));
    }
}
