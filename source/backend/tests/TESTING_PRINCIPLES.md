# Testing Principles

## Core Philosophy

Software should be built from reusable, atomic, distinct components. Tests should validate real functionality at the appropriate level without mocks.

## Testing Hierarchy

### 1. Atomic Function Level
Test individual library functions that do one specific thing:

- **Input**: Pre-saved test data files (downloaded thumbnails, API responses, etc.)
- **Output**: Save results to files for manual inspection and debugging
- **No Mocks**: Test against real APIs and services
- **Purpose**: Validate the core building blocks work correctly

**Examples:**
- `test_thumbnail_analysis_function.py` - Test Bedrock Vision API calls with real images
- `tests/atomic/test_youtube_api.py` - Test individual YouTube API calls
- `test_thumbnail_download.py` - Test downloading thumbnails from URLs

### 2. Service Integration Level
Test service classes that integrate with external APIs and services:

- **Uses**: The atomic functions tested above
- **Tests**: Service class orchestration and external API integration
- **Output**: Save structured results to files
- **Purpose**: Validate that service classes work correctly with external systems

**Examples:**
- `run_service_integration_tests.py` - Test YouTube service integration with live API

### 3. Agent Direct Invocation Level
Test agent code locally without deployment infrastructure:

- **Uses**: Service classes tested above
- **Tests**: Agent tool interfaces and business logic
- **Purpose**: Validate agent integration works locally

**Examples:**
- `test_brand_voice_agent.py` - Test agent tools locally

### 4. Agent Deployed Level
Test deployed agents through AgentCore runtime:

- **Tests**: Real deployed AgentCore runtimes
- **Purpose**: Validate deployed agent functionality
- **Examples:**
- `infrastructure/test_brand_voice_agent_agentcore.py` - Test deployed AgentCore runtime

### 5. Full Stack Integration Level
Test complete deployed system through API Gateway:

- **Tests**: API Gateway → Lambda → AgentCore → Services
- **Purpose**: Validate production deployment works end-to-end
- **Examples:**
- `infrastructure/test_brand_voice_agent_api.py` - Test full deployed stack

## Testing Rules

### DO:
- Test real functionality with real APIs
- Save test outputs to files for inspection
- Use pre-downloaded test data as inputs
- Build tests from atomic → service → agent → deployed → full stack
- Test what the function actually does, not what you think it should do

### DON'T:
- Use mocks (if you want a mock, ask for strategic help instead)
- Test integration before atomic functions work
- Create abstract test frameworks
- Test multiple things in one test
- Skip saving outputs for manual verification

## File Organization

```
backend/
├── tests/
│   ├── TESTING_PRINCIPLES.md          # This file
│   ├── atomic/                        # Atomic function tests
│   │   ├── test_youtube_api.py
│   │   └── test_data/                 # Pre-saved test inputs
│   └── outputs/                       # Test outputs for inspection
├── run_service_integration_tests.py   # Service integration testing
├── test_brand_voice_agent.py          # Agent direct invocation testing
└── infrastructure/
    ├── test_brand_voice_agent_agentcore.py  # Deployed agent testing
    └── test_brand_voice_agent_api.py        # Full stack integration testing
```

## When You Want to Use Mocks

Stop. Ask the user for strategic help. Mocks usually indicate:
- Functions doing too many things (need to be split)
- Testing at wrong abstraction level
- Missing atomic functions that should be tested separately
- Architectural problems that need discussion

## Test Data Management

- **Inputs**: Pre-download and save test data (thumbnails, API responses)
- **Outputs**: Always save test results to files with timestamps
- **Reference**: Keep "golden" outputs for comparison
- **Debugging**: Test outputs should be human-readable for debugging

## Success Criteria

A test passes when:
1. The function does what it's supposed to do with real data
2. Output is saved to a file for verification
3. No exceptions are thrown (unless testing error handling)
4. Results match expected format and content quality

Tests should fail fast and clearly indicate what went wrong.