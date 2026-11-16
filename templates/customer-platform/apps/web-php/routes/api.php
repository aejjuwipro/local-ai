<?php

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Route;
use Illuminate\Support\Facades\Validator;

Route::get('/health', fn () => response()->json(['status' => 'ok']));

Route::post('/v1/ai/answer', function () {
    $validator = Validator::make(request()->all(), [
        'project_id' => ['required', 'regex:/^[a-f0-9]{32}$/'],
        'question' => ['required', 'string', 'max:20000'],
    ]);

    if ($validator->fails()) {
        return response()->json(['errors' => $validator->errors()], 422);
    }

    $baseUrl = rtrim((string) env('AI_ORCHESTRATOR_URL', 'http://ai-orchestrator:8081'), '/');
    try {
        $response = Http::acceptJson()
            ->withToken((string) env('LOCAL_AI_API_KEY'))
            ->timeout(180)
            ->post($baseUrl.'/v1/answer', $validator->validated());
    } catch (ConnectionException) {
        return response()->json(['error' => 'AI service is unavailable'], 502);
    }

    return response()->json($response->json() ?? ['error' => 'AI service returned an invalid response'], $response->status());
});
