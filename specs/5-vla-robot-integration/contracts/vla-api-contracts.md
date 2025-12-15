# VLA System API Contracts

**Feature**: 5-vla-robot-integration
**Date**: 2025-12-07
**Status**: Complete

## Overview

This document defines the API contracts for the Vision-Language-Action (VLA) system, specifying the interfaces between the voice processing, cognitive planning, and robot execution components.

## Voice Processing API

### VoiceCommand Service

#### POST /voice/process
Process audio input and return transcribed text

**Request**:
```
Content-Type: multipart/form-data
Body:
- audio: binary audio data (WAV, MP3)
- language: string (optional, default: "en")
```

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "id": "uuid",
  "transcription": "string",
  "confidence": 0.0-1.0,
  "timestamp": "ISO 8601 datetime",
  "status": "processed|failed"
}
```

**Errors**:
- 400: Invalid audio format
- 422: Audio too long or poor quality
- 500: Processing error

#### GET /voice/status/{command_id}
Get status of a voice processing job

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "id": "uuid",
  "status": "pending|processed|failed",
  "transcription": "string|null",
  "confidence": 0.0-1.0|null,
  "timestamp": "ISO 8601 datetime"
}
```

## Cognitive Planning API

### CognitivePlan Service

#### POST /planning/generate
Generate an action plan from transcribed text

**Request**:
```
Content-Type: application/json
{
  "voice_command_id": "uuid",
  "transcription": "string",
  "robot_capabilities": ["string"]  // Optional robot capabilities filter
}
```

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "id": "uuid",
  "voice_command_id": "uuid",
  "plan_description": "string",
  "action_sequence": [
    {
      "action_type": "string",
      "parameters": {},
      "execution_order": 0,
      "timeout": 0.0
    }
  ],
  "timestamp": "ISO 8601 datetime",
  "status": "pending|approved|rejected"
}
```

**Errors**:
- 400: Invalid transcription or parameters
- 422: Cannot generate plan for given command
- 500: LLM processing error

#### POST /planning/validate
Validate an action plan before execution

**Request**:
```
Content-Type: application/json
{
  "plan_id": "uuid",
  "action_sequence": [...]
}
```

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "plan_id": "uuid",
  "is_valid": true|false,
  "issues": ["string"],
  "suggestions": ["string"]
}
```

## ROS 2 Action Execution API

### ROS2Action Service

#### POST /actions/execute
Execute a sequence of ROS 2 actions

**Request**:
```
Content-Type: application/json
{
  "plan_id": "uuid",
  "action_sequence": [...],
  "robot_id": "uuid"
}
```

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "execution_id": "uuid",
  "status": "executing|completed|failed",
  "progress": [
    {
      "action_id": "uuid",
      "status": "pending|executing|completed|failed",
      "result": "string|null",
      "timestamp": "ISO 8601 datetime"
    }
  ]
}
```

#### GET /actions/status/{execution_id}
Get status of action execution

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "execution_id": "uuid",
  "overall_status": "executing|completed|failed",
  "progress": [...],
  "completion_percentage": 0-100
}
```

## Humanoid Robot API

### Robot Service

#### GET /robot/list
List available humanoid robots

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "robots": [
    {
      "id": "uuid",
      "name": "string",
      "model": "string",
      "status": "idle|executing|error|disconnected",
      "capabilities": ["string"],
      "connection_status": "connected|disconnected|error"
    }
  ]
}
```

#### POST /robot/{robot_id}/execute
Execute action sequence on specific robot

**Request**:
```
Content-Type: application/json
{
  "action_sequence": [...],
  "timeout": 0.0
}
```

**Response**:
```
Status: 200 OK
Content-Type: application/json
{
  "execution_id": "uuid",
  "status": "accepted|rejected",
  "message": "string"
}
```

## Error Response Format

All error responses follow this format:

```
Status: [error code]
Content-Type: application/json
{
  "error": {
    "code": "string",
    "message": "string",
    "details": "string|null"
  }
}
```

## Common Error Codes

- `VOICE_PROCESSING_ERROR`: Issue with voice recognition
- `PLANNING_ERROR`: Issue with cognitive planning
- `EXECUTION_ERROR`: Issue with robot action execution
- `ROBOT_CONNECTION_ERROR`: Issue with robot communication
- `INVALID_INPUT`: Malformed request data
- `RESOURCE_NOT_FOUND`: Requested resource does not exist
- `INTERNAL_ERROR`: Unspecified internal error