#pragma once

#include <chrono>
#include <fstream>
#include <string>

#include <QDateTime>
#include <QDebug>
#include <QString>

#ifndef SCOPED_LOG_ENABLE_FILE
#define SCOPED_LOG_ENABLE_FILE 0
#endif

#ifndef SCOPED_LOG_FILE_PATH
#define SCOPED_LOG_FILE_PATH ""
#endif

#ifndef SCOPED_LOG_TIMESTAMP
#define SCOPED_LOG_TIMESTAMP 0
#endif

class ScopedLogDuration
{
public:
    explicit ScopedLogDuration(const char *functionSignature)
        : m_message(QString::fromUtf8(functionSignature)),
          m_start(std::chrono::steady_clock::now())
    {
        qDebug() << m_message << "start";
#if SCOPED_LOG_ENABLE_FILE
        writeToFile("start");
#endif
    }

    ~ScopedLogDuration()
    {
        auto finish = std::chrono::steady_clock::now();
        auto durationMs = std::chrono::duration_cast<std::chrono::milliseconds>(finish - m_start).count();
        qDebug() << m_message << "stop" << durationMs << "ms";
#if SCOPED_LOG_ENABLE_FILE
        writeToFile("stop", durationMs);
#endif
    }

private:
    void writeToFile(const char *phase, long long durationMs = -1) const
    {
#if SCOPED_LOG_ENABLE_FILE
        const QString filePath = QString::fromUtf8(SCOPED_LOG_FILE_PATH);
        if (filePath.isEmpty()) {
            return;
        }
        std::ofstream stream(filePath.toStdString(), std::ios::app);
        if (!stream.is_open()) {
            return;
        }
#if SCOPED_LOG_TIMESTAMP
        stream << QDateTime::currentMSecsSinceEpoch() << ',';
#endif
        stream << m_message.toStdString() << ',' << phase;
        if (durationMs >= 0) {
            stream << ',' << durationMs << " ms";
        }
        stream << std::endl;
#else
        Q_UNUSED(phase);
        Q_UNUSED(durationMs);
#endif
    }

    QString m_message;
    std::chrono::steady_clock::time_point m_start;
};

#define SCOPED_LOG_UNIQ_NAME(base, line) base##line
#define SCOPED_LOG_UNIQ(base, line) SCOPED_LOG_UNIQ_NAME(base, line)

#define LOG_DURATION(message) \
  ScopedLogDuration SCOPED_LOG_UNIQ(_scopedLogDuration, __LINE__){message}

#define SCOPED_LOG_METHOD(method_name) \
    LOG_DURATION(method_name);

