# Profiler Examples

This directory contains example profiler header files that work with cpp-profiler-injector.

## Files

- **profile_example.h** - Simple C++ profiler using std::chrono
- **scoped_logger_example.h** - Qt-based profiler with file logging support

## Required Macros

For the tool to work, your profiler header must define:

```cpp
#define LOG_DURATION(message) \
  YourProfilerClass UNIQ_ID(__LINE__){message};

#define SCOPED_LOG_METHOD(method_name) \
  LOG_DURATION(method_name)
```

The `SCOPED_LOG_METHOD` macro will be automatically injected into your methods by the tool.
