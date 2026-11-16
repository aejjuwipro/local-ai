<?php

namespace Tests\Feature;

use Illuminate\Http\Client\Request;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;

class HealthTest extends TestCase
{
    public function test_homepage_displays_local_ai_form(): void
    {
        $this->get('/')
            ->assertOk()
            ->assertSee('Ask Local AI');
    }

    public function test_health_endpoint_returns_ok(): void
    {
        $this->getJson('/api/health')
            ->assertOk()
            ->assertJsonPath('status', 'ok');
    }

    public function test_ai_endpoint_validates_project_id(): void
    {
        $this->postJson('/api/v1/ai/answer', [
            'project_id' => '../another-project',
            'question' => 'question',
        ])->assertUnprocessable()->assertJsonValidationErrors('project_id');
    }

    public function test_ai_endpoint_forwards_request_to_orchestrator(): void
    {
        Http::fake([
            'http://ai-orchestrator:8081/v1/answer' => Http::response([
                'answer' => 'Grounded local answer',
                'evidence_status' => 'passed',
            ]),
        ]);

        $this->postJson('/api/v1/ai/answer', [
            'project_id' => '0123456789abcdef0123456789abcdef',
            'question' => 'What is in the project?',
        ])->assertOk()->assertJsonPath('answer', 'Grounded local answer');

        Http::assertSent(function (Request $request): bool {
            return $request->url() === 'http://ai-orchestrator:8081/v1/answer'
                && $request->hasHeader('Authorization', 'Bearer test-local-ai-key')
                && $request['project_id'] === '0123456789abcdef0123456789abcdef';
        });
    }
}
