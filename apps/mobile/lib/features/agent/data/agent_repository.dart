import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/providers.dart';
import 'agent_models.dart';

abstract class AgentRepository {
  Future<List<ThreadSummary>> threads();
  Future<ThreadDetail> thread(String id);
  Future<ThreadSummary> createThread();
  Future<AgentTurn> send(String threadId, String content);
}

class ApiAgentRepository implements AgentRepository {
  ApiAgentRepository(this._api);
  final ApiClient _api;

  @override
  Future<List<ThreadSummary>> threads() async {
    final data =
        await _api.get('/api/v1/agent/threads') as Map<String, dynamic>;
    return [
      for (final t in data['items'] as List)
        ThreadSummary.fromJson(t as Map<String, dynamic>),
    ];
  }

  @override
  Future<ThreadDetail> thread(String id) async => ThreadDetail.fromJson(
    await _api.get('/api/v1/agent/threads/$id') as Map<String, dynamic>,
  );

  @override
  Future<ThreadSummary> createThread() async => ThreadSummary.fromJson(
    await _api.post('/api/v1/agent/threads', body: {}) as Map<String, dynamic>,
  );

  @override
  Future<AgentTurn> send(String threadId, String content) async =>
      AgentTurn.fromJson(
        await _api.post(
              '/api/v1/agent/threads/$threadId/messages',
              body: {'content': content},
            )
            as Map<String, dynamic>,
      );
}

final agentRepositoryProvider = Provider<AgentRepository>(
  (ref) => ApiAgentRepository(ref.watch(apiClientProvider)),
);
