# Profile Instrumenter - Автоматическая инструментация профайлера C++

## Описание

Утилита для автоматического добавления и удаления макросов профилирования `SCOPED_LOG_METHOD` в C++ файлы.

## Возможности

- ✓ Автоматическое добавление `#include "profile.h"`
- ✓ Инструментация всех методов классов (обычные методы, конструкторы, деструкторы)
- ✓ Поддержка методов с инициализаторами конструкторов
- ✓ Автоматическое удаление профайлера
- ✓ Создание резервных копий (.bak файлы)
- ✓ Режим dry-run для предпросмотра изменений
- ✓ Подробный вывод (verbose mode)

## Установка

Программа использует только стандартную библиотеку Python 3. Никаких дополнительных зависимостей не требуется.

```bash
# Проверьте версию Python (требуется 3.6+)
python --version
```

## Использование

### Добавление профайлера

```bash
# Базовое использование (использует "profile.h" без пути)
python profile_instrumenter.py file1.cpp file2.cpp file3.cpp

# С указанием пути к profile.h (автоматический расчет относительных путей)
python profile_instrumenter.py -p sw_main/profile.h file1.cpp file2.cpp

# С абсолютным путем к profile.h
python profile_instrumenter.py -p C:/Users/rda/sw_main/profile.h file1.cpp

# С подробным выводом
python profile_instrumenter.py -v -p sw_main/profile.h file1.cpp

# Предпросмотр изменений без записи
python profile_instrumenter.py --dry-run -p sw_main/profile.h file1.cpp
```

### Удаление профайлера

```bash
# Удалить профайлер из файлов
python profile_instrumenter.py --remove file1.cpp file2.cpp

# Удалить с подробным выводом
python profile_instrumenter.py --remove -v file1.cpp
```

### Опции командной строки

```
positional arguments:
  files                 C++ source files to process

options:
  -h, --help            Show help message
  -r, --remove          Remove profiler instrumentation instead of adding
  -p PATH, --profile-path PATH
                        Path to profile.h file (absolute or relative).
                        If specified, relative include paths will be calculated
                        for each .cpp file. Example: -p sw_main/profile.h
  -d, --dry-run         Show changes without modifying files
  -b, --backup          Create .bak files before modification (enabled by default)
  --no-backup           Do not create backup files
  -v, --verbose         Verbose output
```

## Примеры

### До инструментации

```cpp
#include <QString>
#include <QVariant>

class Interactor {
public:
    void onSaveAlias(QString aliasDevice);
};

void Interactor::onSaveAlias(QString aliasDevice)
{
    emit writeNewDevice(typeDevice.toString(),id.toInt(),aliasDevice);
}
```

### После инструментации

```cpp
#include <QString>
#include <QVariant>
#include "profile.h"

class Interactor {
public:
    void onSaveAlias(QString aliasDevice);
};

void Interactor::onSaveAlias(QString aliasDevice)
{
    SCOPED_LOG_METHOD("Interactor::onSaveAlias")
    emit writeNewDevice(typeDevice.toString(),id.toInt(),aliasDevice);
}
```

## Вывод программы

```
Processing: test_sample.cpp
  [+] Added #include "profile.h"
  [+] Method instrumented
  [+] Method instrumented
  [+] Method instrumented
  Summary: 3 methods instrumented

==================================================
SUMMARY
==================================================
Files processed: 1
Methods instrumented: 3
Methods skipped (already instrumented): 0
Methods removed: 0
Includes added: 1
Includes removed: 0
```

## Что программа делает

### Режим добавления (по умолчанию)

1. **Расчет относительного пути:** Если указан `-p/--profile-path`, программа автоматически рассчитывает относительный путь от каждого .cpp файла до profile.h
2. **Добавление include:** Добавляет `#include "путь/к/profile.h"` после последнего include (если еще не добавлен)
3. **Поиск методов:** Находит все определения методов вида `ClassName::methodName(...)`
4. **Инструментация:** Вставляет `SCOPED_LOG_METHOD("ClassName::methodName")` как первую строку тела метода
5. **Сохранение отступов:** Сохраняет корректные отступы кода
6. **Умный пропуск:** Пропускает методы, которые уже инструментированы
7. **Backup:** Создает backup файл (.bak) перед изменением

### Режим удаления (`--remove`)

1. Удаляет все строки с `SCOPED_LOG_METHOD(...)`
2. Удаляет `#include "profile.h"` если больше нет использований макросов профайлера
3. Создает backup файл перед изменением

## Поддерживаемые конструкции

Программа корректно обрабатывает:

- ✓ Обычные методы: `void Class::method() { ... }`
- ✓ Методы с возвращаемым значением: `int Class::method() { ... }`
- ✓ Const методы: `void Class::method() const { ... }`
- ✓ Конструкторы: `Class::Class(params) { ... }`
- ✓ Конструкторы с инициализаторами: `Class::Class() : member(0) { ... }`
- ✓ Деструкторы: `Class::~Class() { ... }`
- ✓ Методы в одну строку: `void Class::method() { code(); }`
- ✓ Шаблонные классы: `Template<T>::method() { ... }`

## Важные замечания

1. **Программа работает только с .cpp файлами** (расширения: .cpp, .cxx, .cc)
2. **Методы должны быть определены ВНЕ класса** (формат `ClassName::methodName`)
3. **Inline методы внутри класса не обрабатываются** (это сделано специально)
4. **Всегда создаются backup файлы** (можно отключить через `--no-backup`)
5. **Используется UTF-8 кодировка** для чтения/записи файлов
6. **Автоматический расчет путей:** При использовании `-p` программа автоматически рассчитывает корректные относительные пути для каждого .cpp файла

## Примеры расчета относительных путей

```bash
# Структура проекта:
# C:/Users/rda/
#   sw_main/profile.h
#   test_sample.cpp
#   test_dir/sample_deep.cpp

# Для test_sample.cpp:
python profile_instrumenter.py -p sw_main/profile.h test_sample.cpp
# Результат: #include "sw_main/profile.h"

# Для test_dir/sample_deep.cpp:
python profile_instrumenter.py -p sw_main/profile.h test_dir/sample_deep.cpp
# Результат: #include "../sw_main/profile.h"

# Для нескольких файлов одновременно (каждый получит свой корректный путь):
python profile_instrumenter.py -p sw_main/profile.h test_sample.cpp test_dir/sample_deep.cpp
```

## Файл profile.h

Убедитесь, что в вашем `profile.h` добавлен макрос:

```cpp
#define SCOPED_LOG_METHOD(method_name) \
  LOG_DURATION(method_name)
```

Этот макрос уже добавлен в ваш файл `sw_main/profile.h`.

## Безопасность

- Программа всегда создает `.bak` файлы перед изменением (если не отключено)
- Режим `--dry-run` позволяет посмотреть изменения без записи
- Программа не изменяет файлы, которые не являются .cpp файлами
- Все ошибки отлавливаются и выводятся пользователю

## Пакетная обработка

```bash
# Обработать все .cpp файлы в текущей директории (Windows)
python profile_instrumenter.py *.cpp

# Обработать все .cpp файлы в папке (Linux/Mac)
python profile_instrumenter.py src/**/*.cpp

# Использовать find для рекурсивной обработки (Linux/Mac)
find . -name "*.cpp" -exec python profile_instrumenter.py {} +
```

## Восстановление из backup

Если нужно откатить изменения:

```bash
# Windows
for %f in (*.cpp.bak) do copy /Y "%f" "%~nf"

# Linux/Mac
for f in *.cpp.bak; do mv "$f" "${f%.bak}"; done
```

## Устранение неполадок

**Проблема:** "UnicodeEncodeError" в консоли Windows
- **Решение:** Используйте PowerShell или Windows Terminal вместо cmd.exe

**Проблема:** Методы не инструментируются
- **Решение:** Убедитесь, что методы определены как `ClassName::methodName` вне класса, а не inline внутри класса

**Проблема:** Неправильные отступы после инструментации
- **Решение:** Проверьте, что в исходном файле используется последовательный стиль отступов (только пробелы или только табы)

## Лицензия

Программа разработана для внутреннего использования.

## Автор

Создано с помощью Claude Code
