import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'auth/auth_controller.dart';
import 'config/app_config.dart';
import 'network/api_client.dart';

/// Riverpod 3 retries failed providers automatically; we surface errors with an explicit "Try again" instead.
Duration? noAutoRetry(int retryCount, Object error) => null;

final sharedPreferencesProvider = Provider<SharedPreferences>(
  (ref) => throw UnimplementedError('override in main()'),
);
final appConfigProvider = Provider<AppConfig>(
  (ref) => AppConfig.fromEnvironment(),
);

final authProvider = NotifierProvider<AuthController, AuthState>(
  AuthController.new,
);

final apiClientProvider = Provider<ApiClient>((ref) {
  final cfg = ref.watch(appConfigProvider);
  return ApiClient(
    baseUrl: cfg.apiUrl,
    identity: () => ref.read(authProvider).identity,
  );
});
