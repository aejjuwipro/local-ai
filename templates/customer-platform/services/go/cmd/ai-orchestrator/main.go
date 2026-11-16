package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"os"
	"regexp"
	"strings"
	"time"
)

type answerRequest struct {
	ProjectID string `json:"project_id"`
	Question  string `json:"question"`
}

var projectIDPattern = regexp.MustCompile(`^[a-f0-9]{32}$`)

func main() {
	port := os.Getenv("PORT")
	if port == "" {
		port = "8081"
	}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"service": "ai-orchestrator", "status": "ok"})
	})
	mux.HandleFunc("POST /v1/answer", answer)
	server := &http.Server{
		Addr:              ":" + port,
		Handler:           mux,
		ReadHeaderTimeout: 5 * time.Second,
	}
	slog.Info("starting service", "port", port)
	if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		slog.Error("server stopped", "error", err)
		os.Exit(1)
	}
}

func answer(w http.ResponseWriter, r *http.Request) {
	var input answerRequest
	decoder := json.NewDecoder(io.LimitReader(r.Body, 1<<20))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(&input); err != nil || !projectIDPattern.MatchString(input.ProjectID) || strings.TrimSpace(input.Question) == "" || len(input.Question) > 20000 {
		writeJSON(w, http.StatusUnprocessableEntity, map[string]string{"error": "invalid_request"})
		return
	}
	baseURL := strings.TrimRight(os.Getenv("LOCAL_AI_API_URL"), "/")
	apiKey := os.Getenv("LOCAL_AI_API_KEY")
	if baseURL == "" || apiKey == "" {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": "local_ai_not_configured"})
		return
	}
	body, err := json.Marshal(map[string]string{"question": input.Question})
	if err != nil {
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "request_encoding_failed"})
		return
	}
	url := baseURL + "/api/v1/projects/" + input.ProjectID + "/chat"
	request, err := http.NewRequestWithContext(r.Context(), http.MethodPost, url, bytes.NewReader(body))
	if err != nil {
		writeJSON(w, http.StatusInternalServerError, map[string]string{"error": "request_creation_failed"})
		return
	}
	request.Header.Set("Authorization", "Bearer "+apiKey)
	request.Header.Set("Content-Type", "application/json")
	request.Header.Set("Accept", "application/json")
	client := &http.Client{Timeout: 180 * time.Second}
	response, err := client.Do(request)
	if err != nil {
		writeJSON(w, http.StatusBadGateway, map[string]string{"error": "local_ai_unavailable"})
		return
	}
	defer response.Body.Close()
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(response.StatusCode)
	if _, err := io.Copy(w, io.LimitReader(response.Body, 2<<20)); err != nil {
		slog.Warn("could not copy Local AI response", "error", err)
	}
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}
