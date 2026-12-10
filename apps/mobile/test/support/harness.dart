import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/core/config/app_config.dart';
import 'package:nextmove_mobile/core/providers.dart';
import 'package:nextmove_mobile/core/theme/app_theme.dart';
import 'package:shared_preferences/shared_preferences.dart';

Future<ProviderContainer> makeContainer({
  List<Override> overrides = const [],
  String? identity = 'tester@example.com',
  bool demoAuth = true,
}) async {
  SharedPreferences.setMockInitialValues({'nextmove.demo_identity': ?identity});
  final prefs = await SharedPreferences.getInstance();
  return ProviderContainer(
    retry: noAutoRetry,
    overrides: [
      sharedPreferencesProvider.overrideWithValue(prefs),
      appConfigProvider.overrideWithValue(
        AppConfig(apiUrl: 'http://api.test', demoAuthEnabled: demoAuth),
      ),
      ...overrides,
    ],
  );
}

/// Pumps [child] inside the real theme and a ProviderScope with the given fakes.
Future<ProviderContainer> pumpApp(
  WidgetTester tester,
  Widget child, {
  List<Override> overrides = const [],
  String? identity = 'tester@example.com',
  bool demoAuth = true,
}) async {
  // Tall surface so lazily-built ListViews render their whole content in widget tests.
  tester.view.physicalSize = const Size(800, 2600);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  final container = await makeContainer(
    overrides: overrides,
    identity: identity,
    demoAuth: demoAuth,
  );
  addTearDown(container.dispose);
  await tester.pumpWidget(
    UncontrolledProviderScope(
      container: container,
      child: MaterialApp(theme: AppTheme.light(), home: child),
    ),
  );
  return container;
}
