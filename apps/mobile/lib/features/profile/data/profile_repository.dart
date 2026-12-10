import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/providers.dart';
import 'profile_models.dart';

abstract class ProfileRepository {
  Future<Profile> profile();
  Future<void> saveProfile(Profile p);
  Future<Preferences> preferences();
  Future<List<PreferenceResult>> savePreferences(Map<String, Object?> prefs);
}

class ApiProfileRepository implements ProfileRepository {
  ApiProfileRepository(this._api);
  final ApiClient _api;

  @override
  Future<Profile> profile() async => Profile.fromJson(
    await _api.get('/api/v1/profile') as Map<String, dynamic>,
  );

  @override
  Future<void> saveProfile(Profile p) async =>
      _api.put('/api/v1/profile', body: p.toPutJson());

  @override
  Future<Preferences> preferences() async => Preferences.fromJson(
    await _api.get('/api/v1/preferences') as Map<String, dynamic>,
  );

  @override
  Future<List<PreferenceResult>> savePreferences(
    Map<String, Object?> prefs,
  ) async {
    final data =
        await _api.put(
              '/api/v1/preferences',
              body: {
                'preferences': [
                  for (final e in prefs.entries)
                    {'key': e.key, 'value': e.value},
                ],
              },
            )
            as Map<String, dynamic>;
    return [
      for (final r in data['results'] as List)
        PreferenceResult.fromJson(r as Map<String, dynamic>),
    ];
  }
}

final profileRepositoryProvider = Provider<ProfileRepository>(
  (ref) => ApiProfileRepository(ref.watch(apiClientProvider)),
);
