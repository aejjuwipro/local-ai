# Java RAG Demo Application

This is a standalone Java application that demonstrates integration with a local AI system, similar to the Python FastAPI backend in this workspace. It uses HTTP client calls to communicate with the existing Local AI API and can be run independently.

## Project Structure

```
java-rag-demo/
├── pom.xml                              # Maven configuration with dependencies
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/
│   │   │       └── localai/
│   │   │           └── demo/
│   │   │               ├── RAGClient.java            # HTTP client for Local AI API
│   │   │               ├── ProjectService.java        # Project management wrapper
│   │   │               └── ChatClient.java            # LLM chat interface
│   │   └── resources/
│   │       └── application.properties                 # Application configuration
│   └── test/
│       └── java/
│           └── com/
│               └── localai/
│                   └── demo/
│                       └── RAGClientTest.java         # Unit tests
└── README.md                                        # This file
```

## What It Does

The Java application provides:
1. **Project Management**: Create, list, and delete AI projects
2. **Document Retrieval**: Query documents within a project using vector search (Qdrant)
3. **LLM Chat**: Generate answers using the local Qwen3.5 model
4. **API Key Authentication**: Secure communication with the protected API endpoints

## Running the Application

### Prerequisites

- Java 17+ (OpenJDK 17 or Oracle JDK 17+)
- Maven 3.6+ installed and in your PATH
- Local AI Python API running locally (see [QUICKSTART.md](../../docs/QUICKSTART.md))
- Environment variables set:
  - `LOCAL_AI_API_KEY=your_api_key`
  - `QDRANT_API_KEY=your_qdrant_key`

### Option 1: Run with Maven Command

```bash
cd java-rag-demo
mvn clean compile
mvn exec:exec -Dexec.mainClass="com.localai.demo.RAGClient"
```

### Option 2: Use Spring Boot (Recommended for Production)

Create `application.properties`:

```properties
server.port=8080
spring.application.name=java-ai-demo
```

Run the main class with:

```bash
mvn spring-boot:run
```

Access the application at `http://localhost:8080`.

### Option 3: Run as Command-Line Tool (No Server)

For CLI operations only, run from command prompt without starting a server:

```bash
mvn exec:exec -Dexec.mainClass="com.localai.demo.RAGClient"
```

### Option 4: Direct Java Execution

Build the JAR and run directly:

```bash
mvn clean package
java -jar target/java-ai-demo-0.0.1-SNAPSHOT.jar
```

## API Endpoints Supported

| Method | Endpoint | Description | Example Response |
|--------|----------|-------------|------------------|
| GET | `/api/v1/projects` | List all projects | `[{name: "demo", docs: 5}, ...]` |
| POST | `/api/v1/projects` | Create new project | `{id: 123, name: "myproject"}` |
| DELETE | `/api/v1/projects/{id}` | Delete a project | `{success: true}` |
| GET | `/api/v1/rag/retrieve` | Retrieve related documents | Array of document chunks |
| POST | `/v1/chat/completions` | Generate chat response | `{choices: [{message: {...}}]}` |

## Usage Examples

### Get Available Projects

```java
RAGClient client = new RAGClient("your_api_key");
List<Project> projects = client.getProjects();
System.out.println(projects);
// Output: [demo, myproject, project-alpha]
```

### List All Projects with Details

```java
Set<String> projectIds = client.listProjectIds();
for (String id : projectIds) {
    System.out.println("Project: " + id);
}
```

### Delete a Project

```java
boolean deleted = client.deleteProject("demo");
System.out.println(deleted ? "Successfully deleted" : "Failed to delete");
```

### Retrieve Related Documents

```java
String sessionId = "abc-123";
List<String> documentPaths = client.retrieveRelatedDocuments(sessionId);
documentPaths.forEach(path -> System.out.println(path));
// Outputs paths like: project/documents/readme.md/chunk-0.json
```

### Ask AI a Question via Chat

```java
ChatResponse response = client.chatCompletions(
    sessionId,
    "Explain the concept of RAG based on available documents",
    "en"
);
System.out.println(response.getChoices().get(0).getMessage());
// Returns answer from Qwen3.5 model
```

### Execute Full Workflow

```java
public class ExampleUsage {
    public static void main(String[] args) {
        RAGClient client = new RAGClient("your_api_key");
        
        // Step 1: Get available projects
        System.out.println("Available projects: " + client.listProjectIds());
        
        // Step 2: List documents in a project
        String projectId = "demo";
        Set<String> ids = client.getProjectDocs(projectId);
        System.out.println("Documents in '" + projectId + "': " + ids.size() + " docs");
        
        // Step 3: Retrieve related documents for query
        String sessionId = "session-" + System.currentTimeMillis();
        List<String> docs = client.retrieveRelatedDocuments(sessionId);
        
        // Step 4: Generate answer using local LLM
        String question = "What is the purpose of this Local AI project?";
        String response = client.chatCompletions(
            sessionId,
            question,
            "en"
        ).getChoices().get(0).getMessage();
        System.out.println("\nQ: " + question);
        System.out.println("A: " + response);
    }
}
```

## Configuration

Create `src/main/resources/application.properties`:

```properties
# HTTP Client Settings
client.timeout-ms=30000
client.retry-count=2

# API Keys (can also use environment variables)
local-ai-api-key=${LOCAL_AI_API_KEY:your_api_key}
qdrant-api-key=${QDRANT_API_KEY:your_qdrant_key}

# Service URLs (default to localhost if not set)
api-url=http://localhost:8000/api/v1
qdrant-url=http://localhost:6333
```

Or use environment variables directly from `.env` file:

```bash
export LOCAL_AI_API_KEY="your_local_key"
export QDRANT_API_KEY="your_qdrant_key"
```

## Troubleshooting

### API Returns 401 Unauthorized

- Ensure `LOCAL_AI_API_KEY` is set in `.env` before starting the Python API
- Check that the client uses the same key format as configured

### Document Retrieval Empty

- Verify documents exist in a project (`/api/v1/projects/{id}/documents`)
- Check document paths are within the target project scope
- Ensure Qdrant vector index is populated for the query dimension

### LLM Chat Fails or Returns Garbage

- Confirm Qwen3.5 model is available (check via `/v1/chat/completions` endpoint)
- Verify API key has proper permissions for chat completions
- Try `nomic-embed-text:latest` model if embeddings fail

## Testing

Run unit tests with Maven:

```bash
mvn test
```

Or execute a specific test:

```bash
mvn test -Dtest=RAGClientTest#testFullWorkflow
```

## License

Internal use only. See [README.md](../../../README.md) for project documentation.
