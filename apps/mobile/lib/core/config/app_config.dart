import 'dart:io' show Platform;

import 'package:flutter/foundation.dart';

/// Build-time configuration. Override with --dart-define=API_URL=... and --dart-define=DEMO_AUTH=true|false.
class AppConfig {
  const AppConfig({required this.apiUrl, required this.demoAuthEnabled});

  final String apiUrl;
  final bool demoAuthEnabled;

  factory AppConfig.fromEnvironment() {
    const url = String.fromEnvironment('API_URL');
    const demo = String.fromEnvironment('DEMO_AUTH');
    return AppConfig(
      apiUrl: url.isNotEmpty ? url : _defaultUrl(),
      // Demo access is a development shortcut: on by default only in debug builds, never in release.
      demoAuthEnabled: demo.isNotEmpty ? demo == 'true' : kDebugMode,
    );
  }

  static String _defaultUrl() {
    if (!kIsWeb && Platform.isAndroid) {
      return 'http://10.0.2.2:8010'; // emulator -> host loopback
    }
    return 'http://localhost:8010';
  }
}
