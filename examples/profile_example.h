#pragma once

#include <chrono>
#include <fstream>
#include <iostream>
#include <string>
#include <QDateTime>
#include "config/paths.h"

using namespace std;
using namespace std::chrono;

class LogDuration {
public:
  explicit LogDuration(const string& msg = "", const string& filename = "", const bool timeStampEnable = false)
        : timeStampEnable(timeStampEnable),
          message(msg + ": "),
          start(steady_clock::now()),
          log_file(filename) {

        if(timeStampEnable)
            if (!log_file.empty()) {
                  ofstream file_stream(log_file, ios::app);
                  file_stream << QString::number(QDateTime::currentMSecsSinceEpoch()).toStdString();
            }
  }

  ~LogDuration() {

    auto finish = steady_clock::now();
    auto dur = finish - start;
    auto dur_ms = duration_cast<milliseconds>(dur).count();
    cerr << message << dur_ms << " ms" << endl;
    if (!log_file.empty()) {
        ofstream file_stream(log_file, ios::app);
        if(timeStampEnable){
            file_stream << "," << dur_ms << endl;
            return;
        }
      file_stream << dur_ms << " ms" << endl;
    }
  }

private:
  string message;
  steady_clock::time_point start;
  string log_file;
  bool timeStampEnable = false;
};

#define UNIQ_ID_IMPL(lineno) _a_local_var_##lineno
#define UNIQ_ID(lineno) UNIQ_ID_IMPL(lineno)

#define LOG_DURATION(message) \
  LogDuration UNIQ_ID(__LINE__){message};

#define SCOPED_LOG_METHOD(method_name) \
  LOG_DURATION(method_name)
