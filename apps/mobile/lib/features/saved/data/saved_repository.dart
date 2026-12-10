import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/providers.dart';
import 'saved_models.dart';

abstract class SavedRepository {
  Future<List<SavedItem>> list();
  Future<void> save(String jobId);
  Future<void> remove(String jobId);
  Future<void> setStatus(String jobId, String status);
}

class ApiSavedRepository implements SavedRepository {
  ApiSavedRepository(this._api);
  final ApiClient _api;

  @override
  Future<List<SavedItem>> list() async {
    final data = await _api.get('/api/v1/saved-jobs') as Map<String, dynamic>;
    return [
      for (final i in data['items'] as List)
        SavedItem.fromJson(i as Map<String, dynamic>),
    ];
  }

  @override
  Future<void> save(String jobId) async =>
      _api.post('/api/v1/jobs/$jobId/save');

  @override
  Future<void> remove(String jobId) async =>
      _api.delete('/api/v1/saved-jobs/$jobId');

  @override
  Future<void> setStatus(String jobId, String status) async =>
      _api.patch('/api/v1/saved-jobs/$jobId', body: {'status': status});
}

final savedRepositoryProvider = Provider<SavedRepository>(
  (ref) => ApiSavedRepository(ref.watch(apiClientProvider)),
);
