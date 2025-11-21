# C++ Profiler Injector

**Repository:** `cpp-profiler-injector`
**Tagline:** Automated C++ method profiling instrumentation tool

## Overview

C++ Profiler Injector - это мощный Python-инструмент для автоматической инструментации C++ методов с макросами профилирования. Программа интеллектуально анализирует код, рассчитывает относительные пути к профайлеру и добавляет/удаляет макросы SCOPED_LOG_METHOD.

## Key Features

🎯 **Smart Path Calculation** - Автоматический расчет относительных путей от каждого .cpp файла до профайлера
🔍 **Intelligent Detection** - Распознает конструкторы, деструкторы, обычные методы и методы с инициализаторами
💾 **Safe Backups** - Создает .bak файлы перед изменениями
👁️ **Dry-Run Mode** - Предпросмотр изменений без записи
🔄 **Reversible** - Режим удаления для очистки инструментации
📊 **Verbose Logging** - Подробная информация о процессе

## Quick Start

```bash
# Add profiling to files
python profile_instrumenter.py -p path/to/profile.h file1.cpp file2.cpp

# Remove profiling
python profile_instrumenter.py --remove file1.cpp file2.cpp

# Preview changes
python profile_instrumenter.py --dry-run -p profile.h file.cpp
```

## Project Structure

```
cpp-profiler-injector/
├── profile_instrumenter.py      # Main tool
├── README.md                     # Full documentation
├── LICENSE                       # MIT License
├── .gitignore                    # Git ignore rules
└── examples/                     # Profiler examples
    ├── profile_example.h         # Simple C++ profiler
    ├── scoped_logger_example.h   # Qt-based profiler
    └── README.md                 # Examples documentation
```

## Use Cases

- 🏭 **Performance Analysis** - Инструментация production кода для анализа узких мест
- 🐛 **Debugging** - Трейсинг вызовов методов для отладки
- 📈 **Optimization** - Сбор статистики выполнения методов
- 🔬 **Profiling** - Измерение времени выполнения критических секций

## Technical Details

- **Language:** Python 3.6+
- **Dependencies:** None (uses only standard library)
- **Platform:** Cross-platform (Windows, Linux, macOS)
- **File Types:** .cpp, .cxx, .cc
- **Encoding:** UTF-8

## Example Transformation

**Before:**
```cpp
void MyClass::processData()
{
    doWork();
}
```

**After:**
```cpp
void MyClass::processData()
{
    SCOPED_LOG_METHOD("MyClass::processData")
    doWork();
}
```

## Statistics

- **Total Lines:** 895+
- **Main Script:** 409 lines
- **Documentation:** 256 lines
- **Examples:** 2 profiler implementations

## Development

Created as a solution for automated C++ profiling instrumentation with intelligent path resolution and safe backup mechanisms.

## License

MIT License - See LICENSE file for details

---

**Created with:** Claude Code
**First Commit:** 7f842e9 (Nov 21, 2025)
