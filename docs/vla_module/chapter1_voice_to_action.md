# Chapter 1: Voice-to-Action with OpenAI Whisper

## Overview

This chapter introduces the Voice-to-Action component of the Vision-Language-Action (VLA) system. It covers the integration of OpenAI's Whisper API for converting spoken commands into text that can be processed by the cognitive planning system.

## Learning Objectives

By the end of this chapter, you will be able to:
1. Understand the architecture of the voice processing pipeline
2. Implement Whisper API integration for speech-to-text conversion
3. Process and validate audio input for quality assurance
4. Handle voice command errors and edge cases
5. Configure and optimize the voice processing system

## Architecture

The voice processing system consists of three main components:

### 1. Audio Processing Layer
- Handles raw audio input from various sources (microphones, files, streams)
- Performs preprocessing to optimize audio quality for Whisper
- Supports multiple audio formats (WAV, MP3, MP4, M4A, MPGA, MPEG, WebM)

### 2. Whisper Integration Service
- Interfaces with OpenAI's Whisper API
- Manages API authentication and rate limiting
- Converts audio to text with confidence scoring

### 3. Voice Command Model
- Represents processed voice commands with metadata
- Stores transcription results, confidence scores, and processing status
- Enables quality assessment and validation

## Implementation

### Audio Preprocessing

The audio preprocessing pipeline optimizes input for Whisper API:

```python
from src.vla.voice.audio_processing import audio_processor

# Preprocess audio for optimal Whisper performance
preprocessed_path = audio_processor.preprocess_for_whisper("input_audio.wav")
```

Key preprocessing steps include:
- Format conversion to WAV at 16kHz sample rate
- Channel conversion to mono
- Audio normalization for consistent loudness

### Whisper Service Integration

The Whisper service handles API communication:

```python
from src.vla.services.whisper_service import WhisperService

whisper_service = WhisperService()
voice_command = await whisper_service.process_audio_file("preprocessed_audio.wav")
```

### Quality Assessment

The system evaluates transcription quality using multiple factors:

1. **Text Length**: Longer, meaningful text receives higher scores
2. **Complexity**: Diverse character usage indicates better quality
3. **Word Patterns**: Natural word lengths and structures
4. **Punctuation**: Proper sentence structure

```python
# Assess transcription quality
assessment = await whisper_service.assess_transcription_quality(voice_command)
if not assessment['is_valid']:
    print("Transcription quality issues:", assessment['issues'])
```

## API Usage

### Processing Voice Commands

The system provides a REST API endpoint for voice processing:

```
POST /voice/process
Content-Type: multipart/form-data

- audio: audio file (required)
- language: language code (optional, e.g., "en", "es")
```

Example request using curl:
```bash
curl -X POST "http://localhost:8000/voice/process" \
  -H "accept: application/json" \
  -F "audio=@command.wav" \
  -F "language=en"
```

### Response Format

```json
{
  "id": "uuid-string",
  "transcription": "Pick up the red block",
  "confidence": 0.92,
  "status": "processed",
  "timestamp": "2025-12-07T10:30:00.123456",
  "error_message": null
}
```

## Configuration

The voice processing system is configured through environment variables:

```bash
# OpenAI API configuration
OPENAI_API_KEY=your-api-key-here
WHISPER_MODEL=whisper-1

# Quality thresholds
WHISPER_TRANSCRIPTION_THRESHOLD=0.85  # Minimum confidence score

# File paths
AUDIO_INPUT_DIR=./audio_input
AUDIO_OUTPUT_DIR=./audio_output
TEMP_DIR=./temp
```

## Error Handling

The system handles various error scenarios:

- **Invalid Audio Format**: Returns 422 status with supported formats
- **Large Files**: Returns 413 status for files >25MB
- **API Errors**: Returns 422 status with specific error codes
- **Processing Failures**: Returns detailed error messages

## Quality Standards

To meet the 85% accuracy requirement:
- Use clear, high-quality audio input
- Minimize background noise
- Speak clearly with appropriate volume
- Ensure audio format compatibility

## Testing

### Unit Tests

The system includes unit tests for core functionality:

```bash
python -m pytest tests/unit/test_whisper_service.py
```

### Integration Tests

API integration tests verify end-to-end functionality:

```bash
python -m pytest tests/integration/test_voice_api.py
```

## Best Practices

1. **Audio Quality**: Use high-quality microphones and minimize background noise
2. **File Size**: Keep audio files under 25MB (Whisper API limit)
3. **Language Detection**: Specify language when possible for better accuracy
4. **Error Handling**: Implement proper error handling and retry logic
5. **Security**: Secure API keys and validate all inputs

## References

1. OpenAI Whisper API Documentation: https://platform.openai.com/docs/api-reference/audio
2. Audio Format Recommendations for Speech Recognition
3. Quality Assessment Techniques for Automatic Speech Recognition

---

This chapter provides the foundation for voice command processing in the VLA system. The next chapter covers cognitive planning and action sequence generation.